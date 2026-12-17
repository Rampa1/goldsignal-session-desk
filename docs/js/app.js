// GoldSignal Session Desk page. Reads three sources at every refresh and every question:
// the Google Sheet (published CSV), the frozen summary JSON, and the Worker's live block.
// Every figure is shown with its source and time. No key is used or held here.
import { CONFIG } from "./config.js";
import { parseCsv } from "./csv.js";
import { buildPlans, rehearsalState } from "./policy.js";

const $ = (id) => document.getElementById(id);
const state = { sheet: null, summary: null, live: null, changelog: null, events: null, plans: null };

// ---------- small helpers ----------
function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "class") el.className = v; else if (k === "title") el.title = v; else el.setAttribute(k, v);
  }
  for (const k of kids.flat()) if (k != null) el.append(k instanceof Node ? k : document.createTextNode(String(k)));
  return el;
}
const num = (s) => { if (s == null || String(s).trim() === "") return null; const x = Number(String(s).replace(/[^0-9.\-]/g, "")); return Number.isFinite(x) ? x : null; };
const fmtUtc = (iso) => { if (!iso) return "—"; const d = new Date(iso); return d.toLocaleString("en-GB", { timeZone: "UTC", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) + " UTC"; };
// Header clock: day, date, time and location (London: the desk's clock and the 22:45 deadline), e.g. "Sunday 13 Dec 2026 · 03:05 · London"
const fmtLondon = (d) => {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/London", weekday: "long", day: "numeric", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(d).map((x) => [x.type, x.value]));
  return `${p.weekday} ${p.day} ${p.month} ${p.year} · ${p.hour}:${p.minute} · London`;
};
const ago = (iso) => { if (!iso) return ""; const m = Math.round((Date.now() - new Date(iso)) / 60000); return m < 1 ? "just now" : m < 120 ? `${m} min ago` : `${Math.round(m / 60)} h ago`; };
const pct = (x, k = 3) => (x == null ? "—" : `${x.toFixed(k)} %`);
const gbp = (x) => (x == null ? "—" : `£${x.toLocaleString("en-GB")}`);
const truthy = (s) => /^(true|yes|1)$/i.test(String(s || "").trim());

async function getText(url) {
  const r = await fetch(url, { cache: "no-store" });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.text();
}

// ---------- loading ----------
async function loadAll() {
  $("refresh").disabled = true;
  const t = () => new Date().toISOString();
  const tasks = {
    sheet: CONFIG.SHEET_SESSIONS_CSV
      ? getText(CONFIG.SHEET_SESSIONS_CSV).then((x) => ({ rows: parseCsv(x), read_utc: t() }))
      : Promise.reject(new Error("Sheet link not configured")),
    changelog: CONFIG.SHEET_CHANGELOG_CSV
      ? getText(CONFIG.SHEET_CHANGELOG_CSV).then((x) => ({ rows: parseCsv(x), read_utc: t() }))
      : Promise.reject(new Error("change_log link not configured")),
    events: CONFIG.SHEET_EVENTS_CSV
      ? getText(CONFIG.SHEET_EVENTS_CSV).then((x) => ({ rows: parseCsv(x), read_utc: t() }))
      : Promise.resolve(null), // not configured: rule 8 not applied, and the page says so
    summary: getText(CONFIG.SUMMARY_URL).then((x) => ({ ...JSON.parse(x), read_utc: t() })),
    live: CONFIG.WORKER_URL
      ? getText(`${CONFIG.WORKER_URL}/live`).then((x) => ({ ...JSON.parse(x), read_utc: t() }))
      : Promise.reject(new Error("Worker link not configured")),
  };
  const keys = Object.keys(tasks);
  const res = await Promise.allSettled(Object.values(tasks));
  keys.forEach((k, i) => { state[k] = res[i].status === "fulfilled" ? res[i].value : { error: res[i].reason.message, read_utc: t() }; });
  render();
  $("refresh").disabled = false;
}


// Mobile card layout: each body cell carries its column name (and source) as data-label.
function labelCells(table, labels) {
  for (const tr of table.querySelectorAll("tbody tr")) [...tr.children].forEach((td, i) => { if (labels[i]) td.setAttribute("data-label", labels[i]); });
}

// ---------- rendering ----------
function render() {
  const ok = (k) => state[k] && !state[k].error;
  state.plans = ok("sheet") && ok("summary")
    ? buildPlans({ rows: state.sheet.rows, summary: state.summary, live: ok("live") ? state.live : null, nowMs: Date.now(), events: state.events, changelog: state.changelog })
    : { error: "Sheet or summary not read: every session is Stand aside." };
  renderPlan("plan-next", state.plans.next_day, false);
  renderPlan("plan-cur", state.plans.current_day, true);
  renderBanners(); renderLive(); renderSessions(); renderEvents(); renderTonightEvents(); renderChangelog(); renderSources(); renderFoldSummaries();
}

function rehearsalCells() {
  const rows = (state.sheet && state.sheet.rows) || [];
  return rows.flatMap((r) => ["live_override", "risk_budget_override"].filter((c) => (r[c] || "").trim()).map((c) => `${r.session_id}.${c} = "${r[c]}"`));
}

function renderBanners() {
  const b = $("banners"); b.replaceChildren();
  const cells = rehearsalCells();
  if (cells.length) b.append(h("div", { class: "banner warn" }, h("strong", {}, "REHEARSAL: rehearsal values are filled: "), cells.join("; "),
    ". This is not the real decision. Clear them, and log the clearing in change_log, before deciding (rule 7)."));
  const L = state.live;
  const lq = L && L.quote && L.quote.last_quote_utc ? ` Last quote ${fmtUtc(L.quote.last_quote_utc)} (${L.quote.age_minutes} min old).` : "";
  if (L && !L.error && L.status === "stale") b.append(h("div", { class: "banner bad" }, h("strong", {}, "Live feed stale: "), L.status_reason,
    ". Under rule 3 every session is Stand aside.", lq));
  if (L && !L.error && L.status === "closed") b.append(h("div", { class: "banner warn" }, h("strong", {}, "Market closed: "), L.status_reason,
    ". A trading day with no trading is Stand aside; the plan for the next trading day uses Friday's last closed bar.", lq));
  const CC = state.plans && state.plans.change_check;
  if (CC && CC.warning) b.append(h("div", { class: `banner ${CC.checked ? "bad" : "warn"}` }, h("strong", {}, CC.checked ? "Change control: " : "Change check not run: "), CC.warning,
    CC.checked ? ` (${CC.limit})` : ""));
  const NE = state.plans && state.plans.next_day && state.plans.next_day.events;
  if (NE && NE.note) b.append(h("div", { class: `banner ${state.events && state.events.error ? "bad" : "warn"}` }, h("strong", {}, "Scheduled events: "), NE.note, "."));
  if (NE && NE.unreadable_rows.length) b.append(h("div", { class: "banner warn" }, h("strong", {}, "Events tab: "),
    NE.unreadable_rows.map((x) => `row ${x.row} (${x.event}): ${x.problem}`).join("; "), ". These rows are ignored until corrected."));
  if (state.plans && state.plans.error) b.append(h("div", { class: "banner bad" }, h("strong", {}, "No plan: "), state.plans.error));
  for (const k of ["sheet", "summary", "live"]) if (state[k] && state[k].error) b.append(h("div", { class: "banner bad" }, h("strong", {}, `${k} not read: `), state[k].error));
}

function stat(k, v, src) { return h("div", { class: "stat" }, h("div", { class: "k" }, k), h("div", { class: "v" }, v), h("span", { class: "src" }, src)); }

function renderLive() {
  const el = $("live"); el.replaceChildren();
  const L = state.live;
  if (!L || L.error) { el.append(h("p", { class: "muted" }, `Live data not available: ${L ? L.error : "loading"}. Every session is Stand aside until it is.`)); return; }
  const cls = L.status === "ok" ? "ok" : L.status === "closed" ? "warn" : "bad";
  el.append(
    stat("Feed status", h("span", { class: `badge ${cls}` }, L.status), `${L.new_york_time || ""} · checked ${fmtUtc(L.computed_utc)}`),
    stat("ATR(H1) % of price", pct(L.atr_h1_pct), `Twelve Data 1h · bar opening ${fmtUtc(L.atr_bar_open_utc)} · Wilder 14`),
    stat("ATR(H1) in USD", L.atr_h1_usd == null ? "—" : `$${L.atr_h1_usd.toFixed(2)}`, `Twelve Data 1h · bar opening ${fmtUtc(L.atr_bar_open_utc)}`),
    stat("Last quote", L.quote ? `$${L.quote.price.toLocaleString("en-GB", { minimumFractionDigits: 2 })}` : "—",
      L.quote ? `Twelve Data quote · ${fmtUtc(L.quote.last_quote_utc)} · ${L.quote.age_minutes} min old` : "Twelve Data quote"),
    stat("Newest closed bar", fmtUtc(L.newest_closed_bar_close_utc), `${L.newest_bar_age_open_minutes ?? "—"} min of open market ago (limit 120)`),
  );
}

function summaryRow(sid) {
  const S = state.summary; if (!S || S.error) return null;
  const x = S.sessions.find((s) => s.session_id === sid); if (!x) return null;
  return { ...x, h: x[S.policy_history || "full"] };
}

function liveBand(atr, p90, p97) {
  if (atr == null || p90 == null) return ["—", ""];
  if (atr > p97) return ["above P97", "bad"];
  if (atr > p90) return ["above P90", "warn"];
  return ["at or below P90", "ok"];
}

// The badge must show what the plan used (rule 4): "stale" in any row = the whole plan stale; a number in live_override
// replaces live ATR for that row. Both are labelled REHEARSAL. With no rehearsal value it shows the real Twelve Data ATR.
function liveBadge(row, reh, liveAtr, p90, p97) {
  if (reh.stale) return ["REHEARSAL · feed stale", "bad reh", 'live_override "stale" is set in the Sheet: the plan treats the feed as stale for every session'];
  const ov = num(row.live_override);
  if (ov != null) {
    const [band, cls] = liveBand(ov, p90, p97);
    return [`REHEARSAL ${ov.toFixed(3)} % · ${band}`, `${cls} reh`, `live_override ${row.live_override} replaces the live ATR for this row (real Twelve Data ATR ${liveAtr == null ? "not read" : liveAtr.toFixed(3) + " %"})`];
  }
  return [...liveBand(liveAtr, p90, p97), null];
}

function renderSessions() {
  const t = $("sessions"); t.replaceChildren();
  const S = state.summary, Sh = state.sheet, L = state.live;
  const sheetSrc = Sh && !Sh.error ? `Sheet · read ${fmtUtc(Sh.read_utc)}` : "Sheet · not read";
  const sumSrc = S && !S.error ? `Summary v${S.summary_version} · ${S.policy_history} history · built ${fmtUtc(S.built_utc)}` : "Summary · not read";
  const liveSrc = L && !L.error ? `Twelve Data · ${fmtUtc(L.atr_bar_open_utc)}` : "Live · not read";
  t.append(h("thead", {},
    h("tr", { class: "group" }, h("th", {}, ""), h("th", { colspan: 5 }, sheetSrc), h("th", { colspan: 5 }, sumSrc), h("th", {}, liveSrc), h("th", { colspan: 2 }, sheetSrc)),
    h("tr", {}, ...["Session (UTC)", "Enabled", "Risk full", "Min rate", "Spread", "Reversal rate*", "Placebo", "ATR% P90", "ATR% P97", "Typical range", "Live ATR% vs P90/P97", "Notes", "Overrides"]
      .map((c, i) => h("th", { class: [2, 3, 4, 5, 6, 7, 8, 9].includes(i) ? "n" : null }, c)))));
  const tb = h("tbody");
  const reh = rehearsalState((Sh && Sh.rows) || []);
  const ids = (Sh && Sh.rows && Sh.rows.length ? Sh.rows.map((r) => r.session_id) : (S && S.sessions ? S.sessions.map((s) => s.session_id) : []));
  for (const sid of ids) {
    const r = (Sh && Sh.rows && Sh.rows.find((x) => x.session_id === sid)) || {};
    const s = summaryRow(sid);
    const en = r.enabled == null ? null : truthy(r.enabled);
    const [band, cls, tip] = liveBadge(r, reh, L && !L.error ? L.atr_h1_pct : null, s && s.h.atr_pct_p90, s && s.h.atr_pct_p97);
    const ov = ["live_override", "risk_budget_override"].filter((c) => (r[c] || "").trim()).map((c) => `${c}: ${r[c]}`).join("; ");
    tb.append(h("tr", { class: en === false ? "disabled" : null },
      h("td", {}, h("strong", {}, r.session_name || (s && s.session_name) || sid), h("br"), h("span", { class: "muted" }, s ? `${String(s.start_utc).padStart(2, "0")}:00–${String(s.end_utc).padStart(2, "0")}:00` : `${r.start_utc || ""}–${r.end_utc || ""}`)),
      h("td", {}, en == null ? "—" : en ? "yes" : "no"),
      h("td", { class: "n" }, gbp(num(r.risk_full_gbp))),
      h("td", { class: "n" }, num(r.min_hit_rate) == null ? "—" : num(r.min_hit_rate).toFixed(2)),
      h("td", { class: "n" }, num(r.spread_usd) == null ? "—" : `$${num(r.spread_usd).toFixed(2)}`),
      h("td", { class: "n", title: s ? `${s.h.zone_touches.toLocaleString("en-GB")} zone touches` : null }, s ? s.h.hit_rate.toFixed(3) : "—"),
      h("td", { class: "n" }, s && s.h.placebo_hit_rate != null ? s.h.placebo_hit_rate.toFixed(3) : "—"),
      h("td", { class: "n" }, s ? pct(s.h.atr_pct_p90) : "—"),
      h("td", { class: "n" }, s ? pct(s.h.atr_pct_p97) : "—"),
      h("td", { class: "n" }, s ? `$${s.median_15m_range_usd_l3.toFixed(2)}` : "—"),
      h("td", {}, cls ? h("span", { class: `badge ${cls}`, title: tip }, band) : band),
      h("td", {}, r.notes || ""),
      h("td", {}, ov),
    ));
  }
  t.append(tb);
  const SH = "Sheet", SU = "Summary", LV = "Twelve Data";
  labelCells(t, ["", `Enabled · ${SH}`, `Risk full · ${SH}`, `Min rate · ${SH}`, `Spread · ${SH}`, `Reversal rate* · ${SU}`, `Placebo · ${SU}`,
    `ATR% P90 · ${SU}`, `ATR% P97 · ${SU}`, `Typical range · ${SU}`, `Live ATR% vs P90/P97 · ${LV}`, `Notes · ${SH}`, `Overrides · ${SH}`]);
  $("sess-sources").textContent = `${sheetSrc} · ${sumSrc} · ${liveSrc}`;
  $("plan-note").textContent = "* Session reversal rate under the desk's rule (zone touches that moved 1 × ATR away before failing). Random price levels scored as high or higher (placebo column), so it describes the session, not the zones. Typical range: median 15-minute High−Low, Feb 2023–Jan 2026. ";
}

// A source cell: a link shows its site name (the full address stays in the title); text is shown as written.
function sourceCell(v) {
  const m = String(v || "").match(/^(https?:\/\/[^\s]+)(.*)$/);
  if (!m) return v || "";
  let host = m[1]; try { host = new URL(m[1]).hostname.replace(/^www\./, ""); } catch { /* keep as written */ }
  return h("span", {}, h("a", { href: m[1], target: "_blank", rel: "noopener", title: m[1] }, host), m[2]);
}

function renderEvents() {
  const t = $("events"); t.replaceChildren();
  const E = state.events;
  if (!E) { t.append(h("tbody", {}, h("tr", {}, h("td", { class: "muted" }, "events tab not configured: scheduled events are not checked (rule 8 not applied).")))); return; }
  if (E.error) { t.append(h("tbody", {}, h("tr", {}, h("td", { class: "muted" }, `events tab not read: ${E.error}. Every session is Stand aside until it is (rule 8).`)))); return; }
  const cols = ["event_date_utc", "event_time_utc", "event", "country", "impact", "source", "entered_by"];
  const since = Date.now() - 24 * 3600e3;
  const rows = E.rows.filter((r) => { const x = Date.parse(`${r.event_date_utc}T${String(r.event_time_utc || "").padStart(5, "0")}:00Z`); return !Number.isFinite(x) || x >= since; });
  const IMP = { High: "bad", Medium: "warn", Low: "ok" };
  t.append(h("thead", {}, h("tr", {}, ["Date (UTC)", "Time (UTC)", "Event", "Country", "Impact", "Source", "Entered by"].map((c) => h("th", {}, c)))),
    h("tbody", {}, rows.length ? rows.map((r) => h("tr", {}, cols.map((c) => h("td", {}, c === "impact" && IMP[r[c]] ? h("span", { class: `badge ${IMP[r[c]]}` }, r[c])
      : c === "source" ? sourceCell(r[c]) : (r[c] || "")))))
      : h("tr", {}, h("td", { colspan: 7, class: "muted" }, "No events from the last 24 hours onward."))));
  t.append(h("caption", { class: "muted" }, `Sheet events tab · read ${fmtUtc(E.read_utc)} · High = Stand aside, Medium = at most Trade reduced, Low = shown only (rule 8)`));
  labelCells(t, ["Date", "Time", "Event", "Country", "Impact", "Source", "Entered by"]);
  setSum("ev-sum", `· ${rows.length} from the last 24 hours onward · read ${fmtUtc(E.read_utc)}`);
}

function renderChangelog() {
  const t = $("changelog"); t.replaceChildren();
  const C = state.changelog;
  if (!C || C.error) { t.append(h("tbody", {}, h("tr", {}, h("td", { class: "muted" }, `change_log not read: ${C ? C.error : "loading"}`)))); return; }
  const cols = ["change_date", "session_id", "field", "old_value", "new_value", "reason", "changed_by", "approved_by"];
  t.append(h("thead", {}, h("tr", {}, cols.map((c) => h("th", {}, c)))),
    h("tbody", {}, C.rows.slice(-10).reverse().map((r) => h("tr", {}, cols.map((c) => h("td", {}, r[c] || ""))))));
  t.append(h("caption", { class: "muted" }, `Last 10 entries · Sheet change_log tab · read ${fmtUtc(C.read_utc)}`));
  labelCells(t, ["Date", "Session", "Field", "Old", "New", "Reason", "Changed by", "Approved by"]);
}

function renderSources() {
  const t = $("sources"); t.replaceChildren();
  const row = (name, what, s, when) => h("tr", {}, h("td", {}, name), h("td", {}, what),
    h("td", {}, s && !s.error ? h("span", { class: "badge ok" }, "read") : h("span", { class: "badge bad" }, s ? s.error : "loading")), h("td", {}, when));
  t.append(h("thead", {}, h("tr", {}, ["Source", "Provides", "Status", "Time"].map((c) => h("th", {}, c)))),
    h("tbody", {},
      row("Google Sheet · sessions", "risk, thresholds, spreads, notes, rehearsal columns", state.sheet, state.sheet ? `read ${fmtUtc(state.sheet.read_utc)}` : ""),
      row("Google Sheet · events", "scheduled releases and their impact (rule 8)", state.events || { error: "not configured" }, state.events && state.events.read_utc ? `read ${fmtUtc(state.events.read_utc)}` : ""),
      row("Google Sheet · change_log", "threshold changes and approvals; the unlogged-change check (rule 7)", state.changelog, state.changelog ? `read ${fmtUtc(state.changelog.read_utc)}` : ""),
      row("session_summary.json", "reversal rates, ATR% P90/P97, typical range (frozen)", state.summary, state.summary && !state.summary.error ? `built ${fmtUtc(state.summary.built_utc)}` : ""),
      row("Worker → Twelve Data", "live ATR(H1) %, quote, market state", state.live, state.live && !state.live.error ? `computed ${fmtUtc(state.live.computed_utc)} (cache ${state.live.cache})` : ""),
    ));
  labelCells(t, ["", "Provides", "Status", "Time"]);
}


// ---------- plan (computed in code by policy.js; the same module the Worker uses for Claude) ----------
const LVL_CLS = { "Trade full": "ok", "Trade reduced": "warn", "Stand aside": "stand" };
const MODE_TXT = {
  proposal: "Proposal for approval by 22:45 London",
  decided: "Decision time passed: levels fixed at the 22:45 values; a re-check can only lower them",
  "re-check": "Trading day under way: re-check (a level can be lowered, never raised)",
  finished: "Trading day finished",
};
function renderPlan(id, P, showStatus) {
  const el = $(id); el.replaceChildren();
  if (!P) { el.append(h("p", { class: "muted" }, state.plans && state.plans.error ? state.plans.error : "Loading…")); return; }
  const fmtDay = (iso) => new Date(iso).toLocaleString("en-GB", { timeZone: "UTC", weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) + " UTC";
  const used = Math.round((100 * P.committed_gbp) / P.budget_gbp);
  const lu = P.live_used_at_decision || P.live_used_now;
  el.append(
    h("p", { class: "plan-head" },
      h("strong", {}, `Trading day opening ${fmtDay(P.trading_day_opens_utc)}`), " · ",
      `decision by ${new Date(P.decision_deadline_utc).toLocaleString("en-GB", { timeZone: "Europe/London", weekday: "short", hour: "2-digit", minute: "2-digit" })} London`, " · ",
      h("span", { class: "muted" }, P.trading_day ? MODE_TXT[P.mode] : "No trading in this trading day (weekend): every session Stand aside")),
    h("div", { class: "budget", role: "img", "aria-label": `£${P.committed_gbp} of £${P.budget_gbp} committed` },
      h("div", { class: "budget-fill", style: `width:${used}%` })),
    h("p", { class: "src" }, `Risk committed ${gbp(P.committed_gbp)} of ${gbp(P.budget_gbp)} (${gbp(P.unused_gbp)} unused) · `,
      lu && lu.state === "ok" ? `live ATR(H1) ${pct(lu.atr_pct)} from the Twelve Data bar closing ${fmtUtc(lu.bar_close_utc)}` : `live input: ${lu ? lu.reason : "none"}`,
      P.live_used_at_decision ? " (as at the 22:45 decision)" : "", ` · computed by policy.js ${fmtUtc(state.plans.computed_utc)}`),
  );
  if (P.rehearsal.active) el.append(h("p", { class: "banner warn" }, h("strong", {}, "REHEARSAL. "), P.rehearsal.warning));
  const CC = state.plans.change_check;
  if (CC && CC.checked && !CC.ok) el.append(h("p", { class: "banner bad" }, h("strong", {}, "UNLOGGED CHANGE. "), CC.warning));
  const t = h("table", { class: "plan cards" });
  const cols = ["Session (UTC)", "Level", "Risk", ...(showStatus ? ["Status"] : []), "Why"];
  t.append(h("thead", {}, h("tr", {}, cols.map((c, i) => h("th", { class: i === 2 ? "n" : null }, c)))));
  const tb = h("tbody");
  for (const x of P.sessions) {
    const win = `${x.start_utc.slice(11, 16)}–${x.end_utc.slice(11, 16)}`;
    tb.append(h("tr", { class: x.level === "Stand aside" ? "dim" : null },
      h("td", {}, h("strong", {}, x.session_name || x.session_id), " ", h("span", { class: "muted" }, win)),
      h("td", {}, h("span", { class: `badge ${LVL_CLS[x.level]}` }, x.level)),
      h("td", { class: "n" }, gbp(x.risk_gbp)),
      ...(showStatus ? [h("td", {}, x.status)] : []),
      h("td", { class: "why" }, h("ul", {}, x.reasons.map((r) => h("li", {}, r))))));
  }
  t.append(tb);
  labelCells(t, ["", "Level", "Risk", ...(showStatus ? ["Status"] : []), "Why"]);
  el.append(h("div", { class: "table-wrap" }, t), h("p", { class: "note" }, P.approval));
  if (id === "plan-next") el.append(signOff());
}

// Sign-off line for tonight's plan: a form for a person to fill in by hand (on paper or a printout).
// The page records nothing: the approval itself is not captured or checked.
function signOff() {
  const blank = (label) => h("span", { class: "so-field" }, h("span", { class: "so-label" }, label), h("span", { class: "so-line" }, ""));
  return h("div", { class: "signoff", "aria-label": "Sign-off line, to be completed by hand" },
    h("div", { class: "so-row" }, blank("Approved by:"), blank("Decision (approve / refuse):"), blank("Time (London):")),
    h("p", { class: "note" }, "Completed by hand by the Head of Trading Operations. This page does not record or check approvals."));
}

// ---------- folded sections: a one-line summary in each heading, so nothing is hidden without a hint ----------
function setSum(id, text, bad) { const e = $(id); if (!e) return; e.textContent = text; e.classList.toggle("bad", !!bad); }

function renderFoldSummaries() {
  const P = state.plans || {}, C = P.current_day;
  if (!C) setSum("cur-sum", P.error ? "no plan" : "loading", !!P.error);
  else {
    const day = new Date(C.trading_day_opens_utc).toLocaleString("en-GB", { timeZone: "UTC", weekday: "short", day: "numeric", month: "short" });
    const n = C.sessions.filter((x) => x.level !== "Stand aside").length;
    setSum("cur-sum", C.trading_day ? `day opened ${day} · ${gbp(C.committed_gbp)} committed · ${n} session${n === 1 ? "" : "s"} trading` : `day opened ${day} · no trading (weekend)`);
  }
  const Sh = state.sheet, S = state.summary;
  setSum("inputs-sum", Sh && !Sh.error && S && !S.error ? `${Sh.rows.length} sessions · Sheet read ${fmtUtc(Sh.read_utc)} · Summary v${S.summary_version}` : "Sheet or summary not read", !(Sh && !Sh.error && S && !S.error));
  const L = state.changelog;
  const CC = P.change_check;
  const ccTxt = !CC ? "" : !CC.checked ? " · unlogged-change check not run" : CC.ok ? " · Sheet values match the log" : ` · ${CC.unlogged.length} unlogged, ${CC.unapproved.length} unapproved`;
  setSum("log-sum", (L && !L.error ? (L.rows.length ? `${L.rows.length} entr${L.rows.length === 1 ? "y" : "ies"} · last ${L.rows[L.rows.length - 1].change_date || "—"}` : "no entries") : "not read") + ccTxt,
    !(L && !L.error) || !!(CC && CC.checked && !CC.ok));
  const src = [state.sheet, state.events, state.changelog, state.summary, state.live];
  const bad = src.filter((x) => !x || x.error).length;
  setSum("src-sum", bad ? `${bad} of ${src.length} sources not read` : `all ${src.length} sources read`, bad > 0);
}

// Tonight's events: the releases inside the trading day being planned, with the session each one falls in.
function renderTonightEvents() {
  const el = $("ev-tonight"); el.replaceChildren();
  const P = state.plans && state.plans.next_day;
  if (!P) { el.append(h("p", { class: "muted" }, "No plan, so no events checked.")); return; }
  const E = P.events;
  if (!E.checked) { el.append(h("p", { class: `banner ${state.events && state.events.error ? "bad" : "warn"}` }, E.note || "events not checked")); return; }
  const day = new Date(P.trading_day_opens_utc).toLocaleString("en-GB", { timeZone: "UTC", weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) + " UTC";
  if (!E.this_day.length) { el.append(h("p", { class: "muted" }, `No scheduled release in tonight's trading day (opens ${day}).`)); return; }
  const IMP = { High: "bad", Medium: "warn", Low: "ok" };
  el.append(h("p", { class: "muted" }, `In tonight's trading day (opens ${day}):`),
    h("ul", { class: "ev-list" }, E.this_day.map((e) => {
      const t = Date.parse(e.time_utc);
      const s = P.sessions.find((x) => Date.parse(x.start_utc) <= t && t < Date.parse(x.end_utc));
      return h("li", {}, h("span", { class: `badge ${IMP[e.impact] || "stand"}` }, e.impact), " ",
        h("strong", {}, e.event), ` · ${e.time_utc.slice(11, 16)} UTC`, s ? ` · ${s.session_name || s.session_id}` : "", e.country ? ` · ${e.country}` : "");
    })));
}

// ---------- asking ----------
// The model writes light Markdown (**bold**, "- " bullets, blank-line paragraphs, simple tables). It is rendered by building
// DOM nodes from text, never as HTML, so nothing in an answer can run as code on the page.
function inlineMd(text) {
  const parts = String(text).split(/(\*\*[^*]+\*\*)/g).filter((x) => x !== "");
  return parts.map((x) => (/^\*\*[^*]+\*\*$/.test(x) ? h("strong", {}, x.slice(2, -2)) : x));
}
// One plain line saying what the model was given, with each source's time (no code or raw data on the page).
function givenTo(f) {
  const parts = [];
  if (f.plan) parts.push(`the plan computed by code ${fmtUtc(f.plan.computed_utc)}`);
  if (f.live) parts.push(f.live.status === "ok" || f.live.status === "break" ? `Twelve Data ATR(H1) ${f.live.atr_h1_pct?.toFixed(3)} % (bar closing ${fmtUtc(f.live.newest_closed_bar_close_utc)})` : `Twelve Data feed status "${f.live.status}"`);
  if (f.sheet) parts.push(`the sessions tab read ${fmtUtc(f.sheet.read_utc)}`);
  if (f.events && f.events.read_utc) parts.push(`the events tab read ${fmtUtc(f.events.read_utc)}`);
  if (f.summary) parts.push(`summary v${f.summary.summary_version} (${f.summary.policy_history} history)`);
  return `Given to the model: ${parts.join(", ")} and the policy text. No raw price rows.`;
}
function renderAnswer(md) {
  const box = h("div", { class: "ans" });
  const blocks = String(md || "").replace(/\r/g, "").split(/\n\s*\n/);
  for (const b of blocks) {
    const lines = b.split("\n").filter((l) => l.trim() !== "");
    if (!lines.length) continue;
    if (lines.every((l) => /^\s*\|/.test(l))) { // a Markdown table
      const rows = lines.filter((l) => !/^\s*\|[\s:|-]+\|\s*$/.test(l)).map((l) => l.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim()));
      const [head, ...body] = rows;
      box.append(h("div", { class: "table-wrap" }, h("table", {}, h("thead", {}, h("tr", {}, ...head.map((c) => h("th", {}, ...inlineMd(c))))),
        h("tbody", {}, ...body.map((r) => h("tr", {}, ...r.map((c) => h("td", {}, ...inlineMd(c)))))))));
      continue;
    }
    let para = [], list = null;
    const flush = () => { if (para.length) { box.append(h("p", {}, ...para.flatMap((l, i) => (i ? [h("br"), ...inlineMd(l)] : inlineMd(l))))); para = []; } };
    for (const l of lines) {
      const m = l.match(/^(\s*)[-*]\s+(.*)$/);
      if (m) {
        flush();
        if (!list) { list = h("ul"); box.append(list); }
        const li = h("li", {}, ...inlineMd(m[2]));
        if (m[1].length >= 2 && list.lastElementChild) { // an indented bullet: nest under the previous item
          let sub = list.lastElementChild.querySelector(":scope > ul");
          if (!sub) { sub = h("ul"); list.lastElementChild.append(sub); }
          sub.append(li);
        } else list.append(li);
      } else { list = null; para.push(l); }
    }
    flush();
  }
  return box;
}
async function ask(ev) {
  ev.preventDefault();
  const q = $("question").value.trim(); if (!q) return;
  const out = $("answer"); out.replaceChildren();
  if (!CONFIG.WORKER_URL) { out.append(h("p", { class: "muted" }, "Worker link not configured.")); return; }
  $("ask-btn").disabled = true; $("ask-status").textContent = "Reading all sources and asking Claude…";
  loadAll(); // the page re-reads every source at every question
  try {
    const r = await fetch(`${CONFIG.WORKER_URL}/ask`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ question: q }) });
    const j = await r.json();
    if (j.error) throw new Error(j.error);
    const u = j.usage || {};
    out.append(
      renderAnswer(j.answer),
      h("p", { class: "ans-note" }, "AI can make mistakes; a person makes the final decision."),
      h("p", { class: "src" }, `${j.model} · ${fmtUtc(j.facts_sent.asked_utc)} · ${u.input_tokens ?? 0} in / ${u.output_tokens ?? 0} out tokens`,
        u.cache_read_input_tokens ? ` (${u.cache_read_input_tokens} cached)` : "", ` · est. $${j.cost_usd_estimate.toFixed(4)}`,
        j.facts_sent.rehearsal ? " · REHEARSAL" : "", j.truncated ? " · answer cut at the token limit" : ""),
      h("p", { class: "src" }, givenTo(j.facts_sent)),
    );
  } catch (e) {
    out.append(h("p", { class: "banner bad" }, `No answer: ${e.message}`));
  } finally {
    $("ask-btn").disabled = false; $("ask-status").textContent = "";
  }
}

// ---------- start ----------
function tick() { $("clock").textContent = fmtLondon(new Date()); }
$("refresh").addEventListener("click", loadAll);
$("ask-form").addEventListener("submit", ask);
tick(); setInterval(tick, 15000);
loadAll();
