// Decision policy (draft v3: rules 1-7 plus rule 8, scheduled events) in code. One module, used by the page (display) and the Worker (what Claude is given).
// Code computes; the model only explains. Decisions of 12 Dec 2026 are recorded in CLAUDE.md.
import { openMinutesBetween, dayOpenAtOrBefore, isTradingDay, decisionDeadline } from "./clock.js";

export const DAILY_BUDGET_GBP = 10000;
export const LEVELS = ["Stand aside", "Trade reduced", "Trade full"];
const HOUR = 3600e3;

const num = (s) => { if (s == null || String(s).trim() === "") return null; const x = Number(String(s).replace(/[^0-9.\-]/g, "")); return Number.isFinite(x) ? x : null; };
const truthy = (s) => /^(true|yes|1)$/i.test(String(s ?? "").trim());
const hourOf = (s) => { const m = String(s ?? "").match(/^(\d{1,2})/); return m ? Number(m[1]) : null; };
const iso = (ms) => new Date(ms).toISOString();
const r4 = (x) => Math.round(x * 1e4) / 1e4;

// Rehearsal state (rule 4) and the rule-7 warning.
export function rehearsalState(rows) {
  const cells = [];
  for (const r of rows) for (const c of ["live_override", "risk_budget_override"]) if (String(r[c] ?? "").trim()) cells.push({ session_id: r.session_id, column: c, value: String(r[c]).trim() });
  return {
    active: cells.length > 0,
    stale: rows.some((r) => /^stale$/i.test(String(r.live_override ?? "").trim())),
    cells,
    warning: cells.length ? "Rehearsal values are filled. This is a REHEARSAL, not the real decision: clear them and log the clearing in change_log before deciding (rule 7)." : null,
  };
}

// Scheduled events (rule 8), from the Sheet's events tab. Columns: event_date_utc (YYYY-MM-DD), event_time_utc (HH:MM),
// event, country, impact (High / Medium / Low), source, entered_by. Rows that cannot be read are reported, never guessed.
export const EVENT_IMPACTS = ["High", "Medium", "Low"];
export function parseEvents(rows) {
  const events = [], invalid = [];
  (rows || []).forEach((r, i) => {
    const d = String(r.event_date_utc ?? "").trim(), t = String(r.event_time_utc ?? "").trim(), name = String(r.event ?? "").trim();
    const imp = EVENT_IMPACTS.find((x) => x.toLowerCase() === String(r.impact ?? "").trim().toLowerCase());
    const ok = /^\d{4}-\d{2}-\d{2}$/.test(d) && /^\d{1,2}:\d{2}$/.test(t);
    const ms = ok ? Date.parse(`${d}T${t.padStart(5, "0")}:00Z`) : NaN;
    if (!name && !d && !t) return; // blank row
    if (!Number.isFinite(ms) || !imp || !name) { invalid.push({ row: i + 2, event: name || "(no name)", problem: !Number.isFinite(ms) ? "date/time not YYYY-MM-DD and HH:MM (UTC)" : !imp ? "impact not High, Medium or Low" : "no event name" }); return; }
    events.push({ ms, time_utc: iso(ms), event: name, country: String(r.country ?? "").trim(), impact: imp, source: String(r.source ?? "").trim(), entered_by: String(r.entered_by ?? "").trim() });
  });
  events.sort((a, b) => a.ms - b.ms);
  return { events, invalid };
}

// Live input as at instant t (rule 3), from the Worker's ATR series. Future instants use the newest data.
export function liveAt(live, t, nowMs) {
  const tt = Math.min(t, nowMs);
  if (!live || !Array.isArray(live.atr_series) || live.atr_series.length === 0)
    return { state: "stale", reason: `live feed unavailable${live && live.status_reason ? `: ${live.status_reason}` : ""}` };
  if (tt >= nowMs - 60e3 && live.status === "stale") return { state: "stale", reason: live.status_reason };
  let s = null;
  for (const x of live.atr_series) if (Date.parse(x.close_utc) <= tt) s = x;
  if (!s) return { state: "stale", reason: `no closed H1 bar before ${iso(tt)} in the live window` };
  const age = openMinutesBetween(Date.parse(s.close_utc), tt);
  if (age > 120) return { state: "stale", reason: `newest closed H1 bar (closed ${s.close_utc}) was ${age} minutes of open market old at ${iso(tt)} (limit 120)` };
  return { state: "ok", atr_pct: s.atr_pct, bar_close_utc: s.close_utc, age_open_minutes: age };
}

// One plan for one trading day, as the policy stands with the live input `lv` (rules 2-5).
function planWith({ rows, sumById, lv, tradingDay, reh, ev, openMs }) {
  const out = rows.map((r) => {
    const s = sumById[r.session_id];
    const reasons = [];
    const riskOverride = num(r.risk_budget_override);
    const risk = riskOverride ?? num(r.risk_full_gbp) ?? 0;
    let lvl = 2, atrUsed = null, atrSource = null;
    if (!truthy(r.enabled)) { lvl = 0; reasons.push("enabled FALSE"); }
    else if (!s) { lvl = 0; reasons.push("no big-data statistics for this session"); }
    else {
      const minHit = num(r.min_hit_rate), spread = num(r.spread_usd), minTxt = String(r.min_hit_rate ?? "").trim();
      if (minHit == null || s.hit_rate < minHit) { lvl = 0; reasons.push(`reversal rate ${s.hit_rate.toFixed(4)} below min_hit_rate ${minTxt}`); }
      if (spread == null || s.median_range < 4 * spread) { lvl = 0; reasons.push(`typical range $${s.median_range.toFixed(2)} below 4 × spread ($${(4 * (spread ?? 0)).toFixed(2)})`); }
      if (lvl > 0) {
        reasons.push(`qualifies: reversal rate ${s.hit_rate.toFixed(4)} ≥ ${minTxt}, typical range $${s.median_range.toFixed(2)} ≥ $${(4 * spread).toFixed(2)}`);
        if (!tradingDay) { lvl = 0; reasons.push("market closed: this trading day has no trading (weekend)"); }
        else if (reh.stale) { lvl = 0; reasons.push('REHEARSAL: stale feed simulated (live_override "stale")'); }
        else if (lv.state !== "ok" && num(r.live_override) == null) { lvl = 0; reasons.push(`live feed stale: ${lv.reason}`); }
        else {
          const ov = num(r.live_override);
          atrUsed = ov ?? lv.atr_pct;
          atrSource = ov != null ? "live_override (REHEARSAL)" : `Twelve Data, H1 bar closing ${lv.bar_close_utc}`;
          if (atrUsed > s.p97) { lvl = 0; reasons.push(`ATR(H1) ${atrUsed.toFixed(3)} % above P97 ${s.p97.toFixed(3)} %: Stand aside`); }
          else if (atrUsed > s.p90) { lvl -= 1; reasons.push(`ATR(H1) ${atrUsed.toFixed(3)} % above P90 ${s.p90.toFixed(3)} %: one level down`); }
          else reasons.push(`ATR(H1) ${atrUsed.toFixed(3)} % at or below P90 ${s.p90.toFixed(3)} %: level stands`);
        }
        const note = String(r.notes ?? "").trim();
        if (/^STOP\b/.test(note) && lvl > 0) { lvl = 0; reasons.push("note STOP: Stand aside"); }
        else if (/^CAP\b/.test(note) && lvl > 1) { lvl = 1; reasons.push("note CAP: limited to Trade reduced"); }
        // Rule 8: a scheduled event inside the session window. High -> Stand aside; Medium -> at most Trade reduced; Low -> shown.
        if (ev.unread) { if (lvl > 0) { lvl = 0; reasons.push(`events tab not read (${ev.unread}): scheduled events unknown, Stand aside (rule 8)`); } }
        else {
          const w = sessionWindow(r, openMs);
          for (const e of ev.events.filter((x) => x.ms >= w.start && x.ms < w.end)) {
            const at = `${e.event}${e.country ? ` (${e.country})` : ""} at ${e.time_utc.slice(11, 16)} UTC`;
            if (e.impact === "High") { reasons.push(`scheduled event, High impact: ${at}${lvl > 0 ? ": Stand aside" : ""} (rule 8)`); lvl = 0; }
            else if (e.impact === "Medium") { reasons.push(`scheduled event, Medium impact: ${at}${lvl > 1 ? ": limited to Trade reduced" : ""} (rule 8)`); lvl = Math.min(lvl, 1); }
            else reasons.push(`scheduled event, Low impact: ${at}: shown only (rule 8)`);
          }
        }
      }
    }
    return { session_id: r.session_id, session_name: r.session_name, want: lvl, risk_full_gbp: risk, risk_override: riskOverride != null,
      hit_rate: s ? s.hit_rate : null, p90: s ? s.p90 : null, p97: s ? s.p97 : null, spread_to_range: s && num(r.spread_usd) != null ? num(r.spread_usd) / s.median_range : null,
      atr_used_pct: atrUsed, atr_source: atrSource, reasons };
  });

  // Rule 5: fund in order of reversal rate; tie -> lower spread / typical range.
  let left = DAILY_BUDGET_GBP;
  const order = out.filter((x) => x.want > 0).sort((a, b) => (b.hit_rate - a.hit_rate) || (a.spread_to_range - b.spread_to_range));
  for (const x of out) { x.level_code = x.want; x.risk_gbp = 0; }
  for (const x of order) {
    const full = x.risk_full_gbp, half = x.risk_full_gbp / 2;
    if (x.want === 2 && full <= left) { x.risk_gbp = full; left -= full; }
    else if (half <= left) { x.level_code = 1; x.risk_gbp = half; left -= half; if (x.want === 2) x.reasons.push("budget used: full size does not fit, half does"); }
    else { x.level_code = 0; x.reasons.push("budget used: does not fit"); }
  }
  for (const x of out) x.level = LEVELS[x.level_code];
  return out;
}

function sessionWindow(row, openMs) {
  const sh = hourOf(row.start_utc), eh = hourOf(row.end_utc);
  const startOff = (sh - 23 + 24) % 24;
  const dur = ((eh - sh + 24) % 24) || 24;
  return { start: openMs + startOff * HOUR, end: openMs + (startOff + dur) * HOUR };
}

// Plan for the trading day opening at openMs, as seen at nowMs (rule 1 re-check included).
export function dayPlan({ rows, summary, live, openMs, nowMs, events }) {
  const h = summary.policy_history || "full";
  const sumById = Object.fromEntries(summary.sessions.map((s) => [s.session_id, {
    hit_rate: s[h].hit_rate, p90: s[h].atr_pct_p90, p97: s[h].atr_pct_p97, median_range: s.median_15m_range_usd_l3 }]));
  const reh = rehearsalState(rows);
  const tradingDay = isTradingDay(openMs);
  const D = decisionDeadline(openMs);
  const lvNow = liveAt(live, nowMs, nowMs);
  // events: null = tab not configured (rule 8 not applied, said so); {error} = configured but not read (fail safe); else rows.
  const pe = events && !events.error ? parseEvents(events.rows) : { events: [], invalid: [] };
  const ev = { events: pe.events, unread: events && events.error ? events.error : null };
  const dayEvents = pe.events.filter((e) => e.ms >= openMs && e.ms < openMs + 24 * HOUR).map(({ ms, ...e }) => e);
  const nowPlan = planWith({ rows, sumById, lv: lvNow, tradingDay, reh, ev, openMs });

  let mode, sessions, lvD = null;
  if (nowMs < D) {
    mode = "proposal";
    sessions = nowPlan.map((x) => ({ ...x, status: "upcoming" }));
  } else {
    mode = nowMs < openMs ? "decided" : nowMs < openMs + 24 * HOUR ? "re-check" : "finished";
    lvD = liveAt(live, D, nowMs);
    const dPlan = planWith({ rows, sumById, lv: lvD, tradingDay, reh, ev, openMs });
    sessions = rows.map((row, i) => {
      const d = dPlan[i], n = nowPlan[i];
      const w = sessionWindow(row, openMs);
      const status = nowMs >= w.end ? "finished" : nowMs >= w.start ? "in progress" : "upcoming";
      if (status !== "upcoming") return { ...d, status, decision_level: d.level, reasons: [...d.reasons, "decision-time level (session already started)"] };
      if (n.level_code < d.level_code) return { ...n, status, decision_level: d.level, reasons: [...n.reasons, `re-check lowered it from ${d.level} (22:45 decision) to ${n.level}`] };
      const extra = n.level_code > d.level_code ? [`a re-check now would allow ${n.level}, but a re-check never raises a level`] : [];
      return { ...d, status, decision_level: d.level, reasons: [...d.reasons, ...extra] };
    });
  }
  for (const [i, x] of sessions.entries()) Object.assign(x, (({ start, end }) => ({ start_utc: iso(start), end_utc: iso(end) }))(sessionWindow(rows[i], openMs)));
  const committed = sessions.reduce((a, x) => a + x.risk_gbp, 0);
  return {
    trading_day_opens_utc: iso(openMs),
    decision_deadline_utc: iso(D),
    trading_day: tradingDay,
    mode,
    approval: "Proposed plan: the Head of Trading Operations approves or refuses it by 22:45 London. With no approval, every session is Stand aside.",
    live_used_now: lvNow,
    live_used_at_decision: lvD,
    budget_gbp: DAILY_BUDGET_GBP,
    committed_gbp: committed,
    unused_gbp: DAILY_BUDGET_GBP - committed,
    rehearsal: reh,
    events: { checked: !!events && !events.error, note: !events ? "events tab not configured: scheduled events not checked (rule 8 not applied)" : events.error ? `events tab not read: ${events.error}` : null,
      this_day: dayEvents, unreadable_rows: pe.invalid },
    sessions: sessions.map(({ want, spread_to_range, ...x }) => ({ ...x, hit_rate: x.hit_rate == null ? null : r4(x.hit_rate) })),
  };
}

// Both plans the desk needs: the running trading day (re-check) and the next one (tonight's decision).
export function buildPlans({ rows, summary, live, nowMs, events = null }) {
  if (!rows || !rows.length || !summary || !summary.sessions) return { error: "Sheet or summary not available: every session is Stand aside." };
  const cur = dayOpenAtOrBefore(nowMs);
  return {
    computed_utc: iso(nowMs),
    policy: "draft v3 (rule 8: scheduled events)",
    policy_history: summary.policy_history,
    current_day: dayPlan({ rows, summary, live, openMs: cur, nowMs, events }),
    next_day: dayPlan({ rows, summary, live, openMs: cur + 24 * HOUR, nowMs, events }),
  };
}
