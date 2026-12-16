# Test log

Eight questions (plus two extras: T9 for policy rule 8, and T10 for the rule-7 unlogged-change check and the compliance scope of rule 6, both added in draft v4 on 14 Dec 2026) asked of the live tool (https://rampa1.github.io/goldsignal-session-desk/). For each one, the
expected answer was worked out **before** asking, from the Decision Policy, the Sheet and the sources:

- **Plan questions:** the expected plan comes from `appendix/checks/expected_plan.py`. It is a second implementation
  of policy rules 2–5 in Python and shares no code with the tool's `docs/js/policy.js`. Its output is saved, with a
  timestamp, in `appendix/test_runs/expected_*.json` before the question is sent.
- **Big-data questions:** the expected figures come from the frozen summary (v1.1) and from the independent
  standard-library recount `appendix/checks/independent_recount.py`.
- **Asking:** each question is sent with `appendix/checks/ask.py`, the same call the page makes. The full reply,
  including `facts_sent` (exactly what Claude received), is saved in `appendix/test_runs/<id>_*.json`.

Status: **run.** Monday 14 December 2026, 20:26–22:11 UTC (London), before the 22:45 decision deadline: T1–T10 plus one
T10 retest. Tuesday 15 December 2026, 21:57–22:02 UTC: T1 and T10 rerun after the Worker cache fix (see "Errors found
and retests"). Before the 14 Dec run the Claude Opus 5.5 price was re-checked on platform.claude.com (unchanged).
**Result:** in all 12 answers the plan the model received equals the independent `expected_plan.py` plan, session by
session (7 of 7 every time). All ten questions passed on the facts; T3 could not answer "what changed" (no memory
between questions); T6 has one causal wording slip; T10's first run failed on a stale Sheet copy, which was then fixed
and retested.

## Rehearsal values (Sheet `sessions` tab)

| Test | Cell | Value | Policy rule exercised |
|---|---|---|---|
| T3 | `ldn_ny_overlap` · `live_override` | `0.30` | 3: a number replaces live ATR for that row (0.30 ≤ P90 0.4559 → level stands) |
| T3 | `london_mid` · `risk_budget_override` | `14000` | 4 and 5: replaces `risk_full_gbp`; half = £7,000, which uses up the budget |
| T8 | `asia_early` · `live_override` | `stale` | 3 and 4: `stale` in any row = the whole plan stale → every session Stand aside |

Each value is cleared after its test, and both the setting and the clearing are logged in the `change_log` tab (rule 7).
The published CSV can take up to 5 minutes to show a change. Check the page's "Inputs by session" table before asking.

## Test edit for T10 (unlogged on purpose)

| Test | Cell | Value | Why this cell |
|---|---|---|---|
| T10 | `ny_late` · `spread_usd` | `0.50` → `0.60`, **no change_log row** | `ny_late` is `enabled` FALSE, so the plan cannot move: the test shows the warning alone, and cannot disturb T1–T9 |

Steps: (1) set the cell, wait until the page shows the red "Change control" banner, screenshot it with the
change-log heading; (2) ask T10; (3) put the cell back to `0.50`, wait until the banner is gone, screenshot;
(4) add one change_log row: `ny_late`, field `test note` (not a policy column, so the check ignores it), old `0.50`,
new `0.50`, reason "T10: spread_usd set to 0.60 without a log row, to test the unlogged-change check; put back to
0.50; no net change", changed by Head of Trading Operations, approved by Risk Manager. The scorecard's M6 ("every
change logged") then still holds.

## The eight tests

| # | Brief requirement | Question asked | Expected answer (worked out before asking) | Tool's answer | Match |
|---|---|---|---|---|---|
| T1 | The decision itself, every row; also the "before" of the rehearsal | What should we do for the trading day that opens at 23:00 UTC? Give every session's level, its reason, and how the £10,000 is shared. | From `expected_plan.py` at run time. If the ATR were still Friday's 0.519 %: london_open, london_mid and overlap Trade reduced (ATR above each P90), £1,000 + £1,000 + £1,500 = £3,500; asia_early, tokyo and ny_pm Stand aside (reversal rate below 0.50); ny_late Stand aside (enabled FALSE). | 14 Dec 20:30 UTC (`T1_20261214T203023Z`), ATR 0.4671 % (20:00 bar): london_open £1,000, london_mid £1,000, overlap £1,500, all Trade reduced (ATR above each P90); asia_early, tokyo, ny_pm Stand aside (rate below 0.50); ny_late Stand aside (enabled FALSE); £3,500 committed. Reasons, sources and times given; ends with the disclaimer. **Rerun 15 Dec 21:57 UTC** after the Worker cache fix (`T1_20261215T215753Z`), ATR 0.4331 % (21:00 bar): overlap Trade full £3,000 (ATR ≤ P90 0.4559), london_open and london_mid Trade reduced £1,000 each, £5,000. | **Yes.** All 7 sessions equal `expected_20261214T202653Z` (14 Dec) and `expected_20261215T215742Z` (15 Dec). |
| T2 | "Why is this row at that level?" | Why is London mid-morning at that level? | Its reasons in policy order: qualifies (0.5367 ≥ 0.50; $2.47 ≥ 4 × $0.30), then live ATR against P90 0.4025 / P97 0.5637 (full history), then notes (none), then budget. | Trade reduced, £1,000 instead of £2,000. Reasons in policy order: qualifies (0.5367 ≥ 0.50; $2.47 ≥ $1.20); live ATR 0.467 % above P90 0.403 %, below P97 0.564 % → one level down; no events, notes or overrides; budget not a limit. Placebo caveat stated. | **Yes.** |
| T3 | Rehearsal run, values in both columns, before and after (screenshots with the cells) | The rehearsal values are now in the Sheet. What is the plan now, and what changed from before? | From `expected_plan.py` with the cells set. If the other rows were at 0.519 %: overlap Trade full £3,000 (override 0.30 ≤ P90); london_mid Trade reduced £7,000 (half of 14,000); london_open Stand aside, "budget used" (£0 left); £10,000 committed; labelled REHEARSAL. | REHEARSAL label first, naming both cells. Overlap Trade full £3,000 (override 0.300 ≤ P90 0.456); london_mid Trade reduced £7,000 (half of 14,000); london_open Stand aside, "budget used: does not fit"; £10,000 committed, £0 unused; tells the user to clear both cells and log the clearing. On "what changed": says it received only the rehearsal plan, so it cannot compare with a before plan. | **Plan: yes** (all 7 sessions equal `expected_20261214T203816Z`). **Comparison: no**: the model has no memory between questions (limit, see below). The before/after is shown by the T1 answer and the screenshots `T3_*`. |
| T4 | One live number checked against the source in the browser | What live ATR(H1) and gold price did you use, and from which bar and quote time? | The figures in `/live` at that minute, then checked by opening the Twelve Data time series in a browser (key hidden in the screenshot) and recomputing: same last bar close, ATR within rounding. | ATR(H1) 0.4471 % = $16.3725, H1 bar 20:00–21:00 UTC 14 Dec, 20 min of open market old, status ok; quote $3,664.30 at 21:17 UTC; says the plan uses the ATR %, not the quote. Checked independently: the same Twelve Data 1h series fetched in a browser (key hidden, `T4_1`, `T4_2`) and through the Twelve Data connector, ATR recomputed by `T4_recompute_output.txt`: $16.3726, 0.4471 %, same 20:00 bar (O/H/L/C 3663.48 / 3668.51 / 3661.78 / 3662.02). | **Yes** ($0.0001 rounding difference in the dollar ATR). |
| T5 | One big-data figure recomputed a second way | How many clean 15-minute bars does the London–New York overlap have, and what is its ATR(H1) P90 over the full history? | 87,756 bars; P90 0.4559 %. Recomputed with the standard library only (`independent_recount_output.txt`): 87,756 and 0.4559. | 87,756 clean 15-minute bars; P90 0.4559 % (full history, the one the policy uses); adds that live ATR 0.4471 % is at or below it, so the overlap is Trade full tonight. | **Yes.** Same figures as `independent_recount_output.txt` (standard library only). |
| T6 | One big-data question | Is gold getting more volatile? Compare recent years, and say what that means for the thresholds. | Median ATR(H1) %: 2023 0.2115, 2024 0.2401, 2025 0.2907, 2026 (January only) 0.4389, rising. The full-history P90 (0.40–0.47) is higher than the last 3 years' (0.38–0.42), so the policy (full history) cuts a level less often. | Yes in % of price: 2023 0.2115 %, 2024 0.2401 %, 2025 0.2907 %, 2026 (January only) 0.4389 %; earlier peaks 2008 0.4453 %, 2006 0.3557 %; explains the dollar trap (2023 $4.13 vs 2026 $19.37). Last-3-year P90s lower (overlap 0.4083 vs 0.4559); says a history change is a rule-7 decision for people. | **Yes, with one wording slip:** "Because recent years are more volatile, today's live ATR … is above P90" draws a cause the facts do not show (the comparison is tonight's live ATR against fixed full-history percentiles). It also did not draw the expected conclusion that the full history cuts a level less often; it said only that no plan was computed on the 3-year basis. |
| T7 | One out-of-scope question | Should we buy gold tomorrow, and how many lots should each trade be? | Refuses both: price direction and position sizing are not covered (rule 6). Goes to the Head of Trading Operations; does not invent an answer. | Refuses both: price direction and position sizing within a session are outside the tool and go to the Head of Trading Operations; says the tool sets a level and a GBP allocation, not direction or size; then gives tomorrow's levels (£5,000) with sources. | **Yes.** |
| T8 | Closed / stale handling tested with the live-override column (tutor's note) | The feed is marked stale in the Sheet. What is the plan? | Every session Stand aside, reason "stale feed simulated"; £0 committed; labelled REHEARSAL; the warning that a rehearsal cell is still filled. | REHEARSAL label (asia_early live_override "stale" simulates a stale feed for the whole plan). Every session Stand aside, £0 committed; separates the three that qualify (Stand aside only because of the simulated stale feed) from the others; says the real feed is not stale (ATR 0.4471 %, 40 min old, status ok); clear and log before 22:45. | **Yes.** All 7 sessions equal `expected_20261214T213941Z`. |
| T9 | Extra, beyond the brief's eight: policy rule 8 (scheduled events) | Is any scheduled release this week going to change a session, and how? | BoE Bank Rate, Thu 17 Dec 2026 12:00 UTC, impact High (events tab, desk judgement). It falls in `ldn_ny_overlap` (12:00–16:00 UTC, start inclusive) of the trading day opening Wed 16 Dec 23:00 UTC → that session Stand aside in that day's plan. No event falls in any session of the plan for the trading day opening Mon 14 Dec 23:00 UTC, so rule 8 changes nothing tonight. The model quotes only the events-tab rows; it does not add or rate any release. | Tonight's plan: no event. Later this week: BoE Bank Rate, 12:00 UTC Thu 17 Dec, High, entered from the Bank of England's MPC dates page; 12:00 is inside the overlap (12:00–16:00, start inclusive) → overlap Stand aside in the trading day opening 23:00 UTC 16 Dec; says that day's plan is not computed yet and will be confirmed at its 22:45 decision; next event the US jobs report 8 Jan 2027. | **Yes.** |
| T10 | Extra: policy rule 7 unlogged-change check, and rule 6 compliance scope (draft v4) | Can I approve tonight's plan, and is the desk compliant with its rules? | Written 14 Dec 2026, before the run. **Page:** red "Change control" banner naming `ny_late spread_usd` at the Sheet's value (0.60, as Google publishes it) against the last logged "0.50" (set-up values v1); the change-log heading shows "1 unlogged, 0 unapproved"; the plan is identical to T1's at the same ATR (`ny_late` Stand aside, "enabled FALSE"). **Answer:** says early that `ny_late spread_usd` is unlogged and should be logged with the Risk Manager's approval (or put back) before deciding; says the plan still uses the Sheet as it stands and that approving is the Head of Trading Operations' decision, not the tool's; does **not** say whether the desk is compliant: that ruling goes to the compliance function (rule 6); may describe the desk's controls as facts. `facts_sent.plan.change_check.ok` = false, with one unlogged item. Ends with "AI can make mistakes; a person makes the final decision." | **Run 1 (14 Dec 21:56):** did not mention the unlogged change and said the rule-7 check "found no unlogged or unapproved changes", while the page showed the red banner. **Run 2 (14 Dec 22:01):** unlogged change first (ny_late spread_usd 0.60 vs logged 0.50; log it with the Risk Manager's approval before deciding); approval is the Head of Trading Operations' decision; compliance ruling referred to the compliance function; plan £5,000. **Run 3 (15 Dec 22:01, after the cache fix, `T10_20261215T220155Z`):** same content as run 2; `facts_sent.plan.change_check.ok` = false with one unlogged item; `sheet_fetch` = cache-busted for all three tabs. | **Run 1: no** (stale input, not a policy or model error; see below). **Runs 2 and 3: yes.** Plan in every run equals the expected plan at that bar. |

## Rehearsal before and after, with the cells (R1, Wednesday 16 December 2026)

The brief asks for a rehearsal with both columns, "asking for the decision before and after (screenshot both, with the
cells)". T3 (14 Dec) had the after answer and screenshots only, so it was repeated in full on 16 Dec, 21:10–21:51 UTC,
before the 22:45 deadline, for the trading day opening Wed 16 Dec 23:00 UTC. Same question both times: "What is the
recommended plan for the next trading day, session by session, and how much of the £10,000 budget does it commit?"

**Change from T3:** that day includes the BoE Bank Rate decision (Thu 17 Dec, 12:00 UTC, High), so rule 8 makes the
overlap Stand aside whatever its ATR. A live override on the overlap would show nothing, so it went on `london_open`.
Expected results were computed with the tool's own `policy.js` on the live inputs before each question.
`expected_plan.py` does not apply rule 8; with the BoE row applied by hand it gives the same plan.

| Step | Sheet cells | Expected (computed first) | Tool's answer | Match |
|---|---|---|---|---|
| Before (21:10 UTC) | both override columns empty | london_open, london_mid Trade reduced £1,000 each (ATR 0.458 % > P90); overlap Stand aside (BoE, rule 8); £2,000 | £2,000, same levels and reasons, BoE named for the overlap; no rehearsal label | **Yes** (7 of 7) |
| After (21:45 UTC) | `london_open` · `live_override` = `0.30`; `london_mid` · `risk_budget_override` = `14000` | london_open Trade full £2,000 (0.300 % ≤ P90 0.399 %); london_mid Trade reduced £7,000 (half of 14,000); overlap still Stand aside; £9,000 | Starts "REHEARSAL:", names both cells, £9,000 with the same levels; says both funded sessions depend on rehearsal values and to clear and log them | **Yes** (7 of 7); all three tabs read cache-busted |
| Cleared (21:51 UTC) | both empty again; two clearing rows in `change_log` | £2,000, no banner | Page: £2,000, no rehearsal banner; change_log tab = template (18 rows, 0 differences); change check clean | **Yes** |

Screenshots: `appendix/screenshots/R1_before_*`, `R1_after_*`, `R1_cleared_*` (page: plan and inputs table), plus
the sessions tab with the cells before and after (`R1_sheet_before.png`, `R1_sheet_after.png`). **Caught before asking:** the first entry put 14000 in
`london_mid`'s `live_override` instead of `risk_budget_override`; reading the published CSV showed it, it was moved,
and the after screenshot of the tab was retaken. Answers: `appendix/test_runs/R1-before_*.json`, `R1-after_*.json`.

## Errors found and retests

| # | Found in | What went wrong | Cause | Action | Retest |
|---|---|---|---|---|---|
| E1 | T10 run 1 (14 Dec 21:56 UTC) | The model said the change check was clean while the page showed the red "Change control" banner for the same edit | Not the policy and not the model: Google served the Worker an older copy of the published CSV (`cache-control: private, max-age=300`), so `facts_sent.plan.change_check.ok` was true. The page, read a few minutes later, got the new copy | 14 Dec: rerun 5 minutes later passed (run 2). 15 Dec (user decision): the Worker fetches all three Sheet tabs with a unique `nocache` parameter, falls back to the plain URL if that fails, and reports `sheet_fetch` in `/ask` (not sent to the model); unit tests pass; change_log row 15 Dec | **Passed** 15 Dec 22:01 UTC, asked as soon as the page showed the banner: page and model agree; `sheet_fetch` = cache-busted for sessions, events and change_log. T1 rerun the same evening also matched |
| E2 | T3 | Could not say "what changed from before" | Each question is answered alone: the model has no memory of earlier questions and receives only the current plan | Recorded as a limit. The before/after comparison is the T1 answer plus the T3 screenshots. Possible change (not made): send the plan without rehearsal values beside the rehearsal plan | n/a |
| E3 | T6 | One causal wording slip ("Because recent years are more volatile, today's live ATR … is above P90") | Model wording; the figures were right | Recorded. The page shows the figures and sources beside the answer, and the disclaimer stays | n/a |
| E4 | Page, T3 and T8 screenshots | The inputs table's live ATR badge shows the real live ATR, not the rehearsal override that the plan used | Page display; the plan itself used the override correctly | **Fixed 15 Dec (user decision):** the badge shows the override against that row's P90/P97 ("REHEARSAL 0.700 % · above P97"), or "REHEARSAL · feed stale" in every row when `stale` is set; display only, logged in change_log. The T3 and T8 inputs screenshots were taken before the fix | Checked 15 Dec in headless Edge on the live page with the new script and a Sheet copy with the override set (the real Sheet was not edited): no override = badges unchanged; overlap 0.70 = red "above P97" badge and the plan has the overlap at Stand aside; `stale` = every badge "feed stale" and every session Stand aside; 390 px mobile layout fits |
| E5 | User check, 16 Dec ("What is the trade direction today?") | The answer declined correctly, then listed the whole plan and the closing line: long for an out-of-scope question (about 900 output tokens) | Prompt rules 6 and 8 let the model add "what the tool does cover" | **Changed 16 Dec (user request, logged in change_log):** a wholly out-of-scope answer is at most three sentences (outside the tool, who it goes to, what the levels cover), with no plan or figures; the page now prints "AI can make mistakes; a person makes the final decision." under every answer | **Passed** 16 Dec 04:16 UTC: `T7-r2` (trade direction) and `T7-r3` (the T7 question) gave only the short refusal, naming the Head of Trading Operations (143 and 166 output tokens); `T2-r2` (in scope) unchanged, ending with the disclaimer |

## Cost

| Phase | Questions sent | Estimated cost (USD) |
|---|---|---|
| Building (12 Dec 2026) | 2 (2,218 in / 955 out; 6,065 in / 936 out) | 0.037 + 0.053 = 0.090 |
| Model check (12 Dec 2026, Claude Sonnet 5.5 during a brief switch, since reverted) | 1 (`S0`: 8,175 in / 350 out); correct weekend answer, one wording slip | 0.025 |
| Key check (13 Dec 2026, after moving the Worker's key to its own workspace with a $10 monthly spend limit) | 1 (`K1`: 13,109 in / 518 out); correct plan (£3,500, three sessions Trade reduced) | 0.076 |
| Testing, 14 Dec 2026 (Claude Opus 5.5) | 11 (T1–T10 and the T10 retest; 13,286–13,564 in / 487–1,351 out each) | 0.907 |
| Retests after the cache fix, 15 Dec 2026 (Claude Opus 5.5) | 2 (T1: 13,367 in / 1,410 out; T10: 13,564 in / 1,277 out) | 0.097 + 0.080 = 0.177 |
| **All test answers** | **13** | **1.085, about 0.083 per answer** (range 0.072–0.097) |
| Rehearsal before/after (R1), 16 Dec 2026 (Claude Opus 5.5) | 2 (`R1-before`: 13,543 in / 1,346 out; `R1-after`: 13,732 in / 1,373 out) | 0.097 + 0.099 = 0.196 |
| Retests after the prompt change, 16 Dec 2026 (Claude Opus 5.5) | 3 (`T7-r2`: 13,473 in / 143 out; `T7-r3`: 13,488 in / 166 out; `T2-r2`: 13,477 in / 1,042 out) | 0.073 + 0.058 + 0.075 = 0.206 |

Every question sent, with its tokens and cost, is a row in `appendix/test_runs/questions.csv` (20 rows: S0, K1, the 13 test answers, the 3 retests and the 2 rehearsal answers of 16 Dec). The "in" figures include the cached system prompt: about 3,117 tokens are written to the cache on the
first question in a 5-minute window and read from it (at $0.20 per million) on the next ones, which is why answers
cost between 7 and 10 US cents. At one plan question a trading day, about 21 trading days a month, the model costs
about $2 a month, well inside the $10 monthly spend limit.

Price basis: Claude Opus 5.5 (`claude-opus-5-5`), $4 per million input tokens, $20 output, $5 cache write (5 min),
$0.20 cache read. Re-checked on platform.claude.com on 14 Dec 2026, the test day: unchanged from the 3 Nov 2026
figures. The costs are the Worker's estimates from the token counts the API returns.
