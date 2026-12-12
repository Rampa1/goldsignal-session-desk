// Run: node worker/test/policy.test.mjs  (policy engine, docs/js/policy.js, against the frozen summary and the Sheet template)
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { buildPlans } from "../../docs/js/policy.js";
import { parseCsv } from "../src/csv.js";

const summary = JSON.parse(readFileSync(new URL("../../docs/data/session_summary.json", import.meta.url)));
const baseRows = parseCsv(readFileSync(new URL("../../sheet/sessions.csv", import.meta.url), "utf8"));
const U = (s) => Date.parse(s + "Z");
const H = 3600e3;
// Hourly ATR series: fn(closeMs) -> atr %, for closes from `from` to `to` (open-market hours only, like the Worker)
import { nyClosed } from "../../docs/js/clock.js";
function live(from, to, fn, status = "ok") {
  const s = [];
  for (let t = U(from); t <= U(to); t += H) if (!nyClosed(new Date(t - H))) s.push({ close_utc: new Date(t).toISOString(), atr_pct: fn(t) });
  return { status, status_reason: status === "stale" ? "test: stale" : null, atr_series: s };
}
const rowsWith = (patch) => baseRows.map((r) => ({ ...r, ...(patch[r.session_id] || {}), ...(patch["*"] || {}) }));
const lv = (p, id) => p.sessions.find((x) => x.session_id === id);
const levels = (p) => Object.fromEntries(p.sessions.map((x) => [x.session_id, `${x.level}:${x.risk_gbp}`]));

const NOW = U("2026-12-15T12:00:00");                    // Tue, mid trading day
const calm = live("2026-12-13T23:00:00", "2026-12-15T12:00:00", () => 0.30);

// 1. Calm market: overlap, london_mid, london_open full = £7,000 (notebook change test, min_hit_rate 0.50)
let P = buildPlans({ rows: baseRows, summary, live: calm, nowMs: NOW }).next_day;
assert.equal(P.mode, "proposal");
assert.equal(P.committed_gbp, 7000);
assert.deepEqual([lv(P, "ldn_ny_overlap").level, lv(P, "london_mid").level, lv(P, "london_open").level], ["Trade full", "Trade full", "Trade full"]);
assert.equal(lv(P, "ny_late").reasons[0], "enabled FALSE");
assert.equal(lv(P, "tokyo").level, "Stand aside");

// 2. ATR 0.42 %: above P90 for london_open (0.3985) and london_mid (0.4025), below overlap P90 (0.4559) -> £5,000
P = buildPlans({ rows: baseRows, summary, live: live("2026-12-13T23:00:00", "2026-12-15T12:00:00", () => 0.42), nowMs: NOW }).next_day;
assert.deepEqual(levels(P).ldn_ny_overlap, "Trade full:3000");
assert.deepEqual([levels(P).london_mid, levels(P).london_open], ["Trade reduced:1000", "Trade reduced:1000"]);
assert.equal(P.committed_gbp, 5000);

// 3. ATR 0.60 %: above P97 for london_open/mid -> Stand aside; overlap above P90 only -> reduced £1,500
P = buildPlans({ rows: baseRows, summary, live: live("2026-12-13T23:00:00", "2026-12-15T12:00:00", () => 0.60), nowMs: NOW }).next_day;
assert.equal(levels(P).ldn_ny_overlap, "Trade reduced:1500");
assert.equal(P.committed_gbp, 1500);

// 4a. Saturday: next 23:00 UTC open is not a trading day -> all Stand aside, market closed
const fri = live("2026-12-10T23:00:00", "2026-12-11T22:00:00", () => 0.30);
P = buildPlans({ rows: baseRows, summary, live: { ...fri, status: "closed" }, nowMs: U("2026-12-12T15:00:00") }).next_day;
assert.equal(P.trading_day, false); assert.equal(P.committed_gbp, 0);
assert.match(lv(P, "ldn_ny_overlap").reasons.join(" "), /market closed/);
// 4b. Sunday noon: Monday's trading day (opens Sun 23:00 UTC) planned from Friday's last bar -> £7,000
P = buildPlans({ rows: baseRows, summary, live: { ...fri, status: "closed" }, nowMs: U("2026-12-13T12:00:00") }).next_day;
assert.equal(P.trading_day, true); assert.equal(P.committed_gbp, 7000);
assert.equal(P.live_used_now.bar_close_utc, "2026-12-11T22:00:00.000Z");
// 4c. Decision deadline is 22:45 London: 22:45 UTC in December, 21:45 UTC in July
assert.equal(P.decision_deadline_utc, "2026-12-13T22:45:00.000Z");
const jul = buildPlans({ rows: baseRows, summary, live: calm, nowMs: U("2026-07-14T12:00:00") }).next_day;
assert.equal(jul.decision_deadline_utc, "2026-07-14T21:45:00.000Z");

// 5a. Re-check lowers: calm (0.30) at the 22:45 decision on Mon 14 Dec, 0.42 now (Tue 08:30)
const NOW2 = U("2026-12-15T08:30:00");
const rising = live("2026-12-13T23:00:00", "2026-12-15T08:00:00", (t) => (t <= U("2026-12-14T22:00:00") ? 0.30 : 0.42));
P = buildPlans({ rows: baseRows, summary, live: rising, nowMs: NOW2 }).current_day;
assert.equal(P.mode, "re-check");
assert.equal(lv(P, "london_open").status, "in progress"); assert.equal(lv(P, "london_open").level, "Trade full");
assert.equal(lv(P, "london_mid").level, "Trade reduced"); assert.match(lv(P, "london_mid").reasons.join(" "), /re-check lowered it from Trade full/);
assert.equal(lv(P, "ldn_ny_overlap").level, "Trade full");
// 5b. Re-check never raises: 0.42 at the decision, calm now -> london_mid stays reduced
const falling = live("2026-12-13T23:00:00", "2026-12-15T08:00:00", (t) => (t <= U("2026-12-14T22:00:00") ? 0.42 : 0.30));
P = buildPlans({ rows: baseRows, summary, live: falling, nowMs: NOW2 }).current_day;
assert.equal(lv(P, "london_mid").level, "Trade reduced"); assert.match(lv(P, "london_mid").reasons.join(" "), /never raises/);

// 6a. Rehearsal "stale" in one row -> whole plan Stand aside, warning shown
P = buildPlans({ rows: rowsWith({ tokyo: { live_override: "stale" } }), summary, live: calm, nowMs: NOW }).next_day;
assert.equal(P.committed_gbp, 0); assert.equal(P.rehearsal.active, true); assert.match(P.rehearsal.warning, /REHEARSAL/);
// 6b. live_override number on overlap only -> overlap reduced (0.50 > P90 0.4559)
P = buildPlans({ rows: rowsWith({ ldn_ny_overlap: { live_override: "0.50" } }), summary, live: calm, nowMs: NOW }).next_day;
assert.equal(levels(P).ldn_ny_overlap, "Trade reduced:1500"); assert.equal(lv(P, "ldn_ny_overlap").atr_source, "live_override (REHEARSAL)");
assert.equal(P.committed_gbp, 5500);
// 6c. risk_budget_override £9,000 on overlap -> london_mid gets half (budget used), london_open nothing
P = buildPlans({ rows: rowsWith({ ldn_ny_overlap: { risk_budget_override: "9000" } }), summary, live: calm, nowMs: NOW }).next_day;
assert.deepEqual([levels(P).ldn_ny_overlap, levels(P).london_mid, levels(P).london_open], ["Trade full:9000", "Trade reduced:1000", "Stand aside:0"]);
assert.match(lv(P, "london_open").reasons.join(" "), /budget used/); assert.equal(P.committed_gbp, 10000);

// 7. Notes: STOP and CAP; any other note changes nothing
P = buildPlans({ rows: rowsWith({ ldn_ny_overlap: { notes: "STOP FOMC" }, london_mid: { notes: "CAP thin liquidity" }, london_open: { notes: "stop watching" } }), summary, live: calm, nowMs: NOW }).next_day;
assert.deepEqual([levels(P).ldn_ny_overlap, levels(P).london_mid, levels(P).london_open], ["Stand aside:0", "Trade reduced:1000", "Trade full:2000"]);

// 8. min_hit_rate 0.55 everywhere -> only overlap, £3,000 (notebook change test)
P = buildPlans({ rows: rowsWith({ "*": { min_hit_rate: "0.55" } }), summary, live: calm, nowMs: NOW }).next_day;
assert.equal(P.committed_gbp, 3000);

// 9. Stale feed on a weekday: newest bar closed 05:00, now 12:00 -> every session Stand aside
P = buildPlans({ rows: baseRows, summary, live: live("2026-12-13T23:00:00", "2026-12-15T05:00:00", () => 0.30), nowMs: NOW }).next_day;
assert.equal(P.committed_gbp, 0); assert.match(lv(P, "ldn_ny_overlap").reasons.join(" "), /stale/);

// 10. Daily break is not "closed": Tue 22:45 UTC (17:45 NY) decision with bars to the 21:00-22:00 close -> £7,000
P = buildPlans({ rows: baseRows, summary, live: { ...live("2026-12-13T23:00:00", "2026-12-15T22:00:00", () => 0.30), status: "break" }, nowMs: U("2026-12-15T22:40:00") }).next_day;
assert.equal(P.committed_gbp, 7000);

console.log("policy.test: all assertions passed");
