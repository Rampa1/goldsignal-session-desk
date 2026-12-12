// Run: node worker/test/market.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { nyClosed, marketState, openMinutesBetween, buildLive, wilderAtr } from "../src/market.js";

const U = (s) => new Date(s + "Z");
// Clock rule (winter, NY = UTC-5)
assert.equal(nyClosed(U("2026-12-12T15:00:00")), true, "Saturday closed");
assert.equal(nyClosed(U("2026-12-11T21:45:00")), false, "Fri 16:45 NY open");
assert.equal(nyClosed(U("2026-12-11T22:00:00")), true, "Fri 17:00 NY closed");
assert.equal(nyClosed(U("2026-12-13T22:59:00")), true, "Sun 17:59 NY closed");
assert.equal(nyClosed(U("2026-12-13T23:00:00")), false, "Sun 18:00 NY reopen");
assert.equal(nyClosed(U("2026-12-14T22:30:00")), true, "Mon 17:30 NY daily break");
assert.equal(nyClosed(U("2026-12-14T23:00:00")), false, "Mon 18:00 NY open");
// Summer (NY = UTC-4): break is 21:00 UTC
assert.equal(nyClosed(U("2026-07-14T21:00:00")), true, "summer break 21:00 UTC");
assert.equal(nyClosed(U("2026-07-14T22:00:00")), false, "summer 22:00 UTC open");
assert.equal(marketState(U("2026-12-12T15:00:00")), "weekend");
assert.equal(marketState(U("2026-12-14T22:30:00")), "break");
assert.equal(marketState(U("2026-12-14T23:30:00")), null);
// Open-market minutes skip the weekend: Fri 21:00 UTC -> Sun 23:30 UTC = 60 (Fri 16-17 NY) + 30 = 90
assert.equal(openMinutesBetween(U("2026-12-11T21:00:00").getTime(), U("2026-12-13T23:30:00").getTime()), 90);

// ATR on the fixture vs the scratch computation of 12 Dec 2026 (break hour dropped): ATR% 0.526, $19.63
const fx = JSON.parse(readFileSync(new URL("./fixture_td_1h_2026-12-11.json", import.meta.url)));
const now = U("2026-12-11T22:30:00").getTime();          // Friday, just after the close
const live = buildLive({ values: fx.values, quote: null, nowMs: now });
assert.equal(live.status, "closed");
assert.equal(live.bars.dropped_closed_hours, 2, "two 17:00 NY break bars in the window");
assert.ok(Math.abs(live.atr_h1_pct - 0.526) < 0.001, `ATR% ${live.atr_h1_pct}`);
assert.ok(Math.abs(live.atr_h1_usd - 19.63) < 0.01, `ATR $ ${live.atr_h1_usd}`);
assert.equal(live.atr_bar_open_utc, "2026-12-11T21:00:00.000Z");
// Same data seen at Monday 01:00 UTC (Sun 20:00 NY): 2 h of open market since Fri 22:00 UTC -> 120, not stale
const mon = buildLive({ values: fx.values, quote: null, nowMs: U("2026-12-14T01:00:00").getTime() });
assert.equal(mon.newest_bar_age_open_minutes, 120);
assert.equal(mon.status, "ok");
const mon2 = buildLive({ values: fx.values, quote: null, nowMs: U("2026-12-14T01:05:00").getTime() });
assert.equal(mon2.status, "stale");
assert.equal(wilderAtr([]), null);
console.log("market.test: all assertions passed", { atr_pct: live.atr_h1_pct, atr_usd: live.atr_h1_usd });
// Daily break: status "break" (not closed, not stale), ATR series present
const brk = buildLive({ values: fx.values, quote: null, nowMs: U("2026-12-10T22:30:00").getTime() });
assert.equal(brk.status, "break");
assert.ok(brk.atr_series.length > 0 && brk.atr_series.every((x) => x.close_utc && x.atr_pct > 0));
console.log("market.test: break checks passed");
