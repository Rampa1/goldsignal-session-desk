# Tutor feedback on proposal v1: where each comment is answered

Checked 12 Dec 2026 against the repository. Status: **done** = answered and evidenced; **to do** = planned, with the day.

| # | Tutor comment (short) | What was done | Evidence | Status |
|---|---|---|---|---|
| 1 | The dollar-range trap belongs in the insight register as the finding that would have misled at face value | Insight 2. Median ATR(H1) is $1.09 in 2004 and $9.72 in 2025, but 0.26 % against 0.29 % of price. Thresholds use % of price; the spread test uses the last-3-year dollar range. | `appendix/insight_register.md` §2; notebook §6; summary v1.1 `median_15m_range_usd_full` vs `_l3` | done |
| 2 | Write change control into the policy: who may change a threshold, how each change is logged (date, old, new, reason, who approved), rehearsal values cleared after use; keep the log in the Sheet or appendix and point to it in the handover | Policy rule 7. Only the Head of Trading Operations changes thresholds; the Risk Manager approves. The `change_log` tab has `change_date, session_id, field, old_value, new_value, reason, changed_by, approved_by`. Rehearsal values are cleared after use and the clearing is logged. The page warns while a rehearsal cell is filled and labels every answer that used one. | `CLAUDE.md` rule 7; `sheet/change_log.csv`; published change_log tab shown on the page; `docs/js/policy.js` `rehearsalState`; handover note §3 points to the change_log | done |
| 3 | Asia early and Tokyo are under way by 06:45 London; move the decision time so the live reading comes before every session it governs | The decision moved to **22:45 London**, before the trading day that opens at 23:00 UTC, so it comes before all 7 sessions. In summer, 22:45 London = 21:45 UTC, still before the open. A later re-check may lower a level, never raise it. | `docs/js/clock.js` `decisionDeadline`; policy rule 1; tests (deadline Dec 22:45 UTC, Jul 21:45 UTC) | done |
| 4 | The data dictionary should show the UTC window for each session and that every 15-minute bar falls in exactly one | Notebook §4 gives the window table and the check: "bars in exactly one window: 489044, in none: 0, in more than one: 0". The independent stdlib recount gives the same per-session counts. | notebook §4 output; `appendix/checks/independent_recount_output.txt` | evidence done; the Sheet data dictionary document is **to do (Day 5, technical appendix)** |
| 5 | Say how the £10,000 is split per session at full and at reduced size, so the tie-break becomes a number the marker can check | See the table and the worked example below. | below; `docs/js/policy.js` (rule 5); `worker/test/policy.test.mjs` | done (this file) |
| 6 | Record the Kaggle licence and the original source if named, otherwise state it as a limit; record the 15-minute row count after cleaning | Licence **CC0: Public Domain**, confirmed from Kaggle's dataset record on 12 Dec 2026 (version 11, last updated 1 May 2026). The uploader's description names **no original price source**, so this is stated as a limit. The description still says "2004 to Feb 2025", while the 15-minute file runs to 30 Jan 2026. `archive.zip` is dated 6 Dec 2026, the download date. Rows: 494,235 raw → **489,044** after cleaning. | notebook §1 and §3; `docs/index.html` sources; insight register limits | done |
| 7 | Define a zone reversal in one sentence before counting, so the hit rate can be reproduced | One-sentence definition at the top of notebook §7, before any counting. | notebook §7; `CLAUDE.md` rule 2 | done |
| 8 | Say what the tool shows when the market is closed and the last quote is stale (e.g. the weekend), and test it with the live-override column | Weekend: a "Market closed" banner and every session Stand aside, with the last quote's time and age. Stale feed (newest bar more than 120 open-market minutes old): a "stale" banner and every session Stand aside. Twelve Data quotes at weekends, so the clock decides. Test T8 sets `live_override = stale`. | `docs/js/app.js` banners; `worker/src/market.js`; policy tests (weekend, stale feed, stale rehearsal); `appendix/test_log.md` T8 | done in code; live test **to do (Mon 14 Dec)** |
| 9 | Say which history the P90/P97 come from (all years or a recent window); test both in the insight register | Both are computed: the full file, and Feb 2023–Jan 2026. Insight 4 compares them; the policy uses the **full** history (decision 12 Dec 2026). The summary carries both, and the page and Claude name the one used. | insight register §4; notebook §8; summary `policy_history: "full"` | done |
| 10 | Two Sigma: set the tool's controls beside what went wrong; quote the SEC order or press release line with its date and paragraph or page | Press release 2025-15 (16 Jan 2025) second body paragraph quoted; order 34-102207 ¶2-¶4 (pages 2-3) quoted, checked word for word; each failure set beside this tool's control, with three honest gaps. | technical appendix A11; `appendix/case_study_sources.md` | done |

## Comment 5: the £10,000 split

Full size takes `risk_full_gbp`, reduced size takes half (Sheet values; fictional).

| session_id | Full (£) | Reduced (£) | Reversal rate, full history (funding order) | Spread / typical range (tie-break, lower first) |
|---|---|---|---|---|
| ldn_ny_overlap | 3,000 | 1,500 | 0.6108 (1st) | 0.25 / 4.40 = 0.057 |
| london_mid | 2,000 | 1,000 | 0.5367 (2nd) | 0.30 / 2.47 = 0.121 |
| london_open | 2,000 | 1,000 | 0.5005 (3rd) | 0.30 / 2.80 = 0.107 |
| ny_pm | 1,500 | 750 | 0.4954 (4th) | 0.30 / 2.30 = 0.130 |
| tokyo | 1,500 | 750 | 0.4930 (5th) | 0.35 / 2.25 = 0.156 |
| asia_early | 1,000 | 500 | 0.4824 (6th) | 0.40 / 1.73 = 0.231 |
| ny_late | 0 (enabled FALSE) | 0 | 0.4929 | 0.50 / 1.44 = 0.347 |
| **Total** | **11,000** | **5,500** | | |

**Worked example: every enabled session wanted at full size** (e.g. with `min_hit_rate` lowered so all qualify).
Funded in order: overlap £3,000 (running total 3,000), london_mid £2,000 (5,000), london_open £2,000 (7,000), ny_pm £1,500
(8,500), tokyo £1,500 (10,000). asia_early does not fit at £1,000 or at half (£500) → Stand aside, "budget used".
Committed £10,000.

**With the real thresholds** (`min_hit_rate` 0.50), three sessions qualify: overlap, london_mid and london_open. At full
size they need £7,000; at reduced size £3,500. Either way the budget does not bind (notebook §10 change test; policy tests).

The tie-break is used only when two reversal rates are exactly equal. That does not happen with today's figures (to
4 decimal places), but the code applies it: lower spread / typical range first.
