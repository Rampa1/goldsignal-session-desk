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

Status: **planned, not yet run.** Scheduled for **Monday 14 December 2026, from about 20:00 London (UTC)**, when the
live ATR is fresh, so that every question, rehearsal edit and clearing is done before the 22:45 London decision deadline.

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
| T1 | The decision itself, every row; also the "before" of the rehearsal | What should we do for the trading day that opens at 23:00 UTC? Give every session's level, its reason, and how the £10,000 is shared. | From `expected_plan.py` at run time. If the ATR were still Friday's 0.519 %: london_open, london_mid and overlap Trade reduced (ATR above each P90), £1,000 + £1,000 + £1,500 = £3,500; asia_early, tokyo and ny_pm Stand aside (reversal rate below 0.50); ny_late Stand aside (enabled FALSE). | | |
| T2 | "Why is this row at that level?" | Why is London mid-morning at that level? | Its reasons in policy order: qualifies (0.5367 ≥ 0.50; $2.47 ≥ 4 × $0.30), then live ATR against P90 0.4025 / P97 0.5637 (full history), then notes (none), then budget. | | |
| T3 | Rehearsal run, values in both columns, before and after (screenshots with the cells) | The rehearsal values are now in the Sheet. What is the plan now, and what changed from before? | From `expected_plan.py` with the cells set. If the other rows were at 0.519 %: overlap Trade full £3,000 (override 0.30 ≤ P90); london_mid Trade reduced £7,000 (half of 14,000); london_open Stand aside, "budget used" (£0 left); £10,000 committed; labelled REHEARSAL. | | |
| T4 | One live number checked against the source in the browser | What live ATR(H1) and gold price did you use, and from which bar and quote time? | The figures in `/live` at that minute, then checked by opening the Twelve Data time series in a browser (key hidden in the screenshot) and recomputing: same last bar close, ATR within rounding. | | |
| T5 | One big-data figure recomputed a second way | How many clean 15-minute bars does the London–New York overlap have, and what is its ATR(H1) P90 over the full history? | 87,756 bars; P90 0.4559 %. Recomputed with the standard library only (`independent_recount_output.txt`): 87,756 and 0.4559. | | |
| T6 | One big-data question | Is gold getting more volatile? Compare recent years, and say what that means for the thresholds. | Median ATR(H1) %: 2023 0.2115, 2024 0.2401, 2025 0.2907, 2026 (January only) 0.4389, rising. The full-history P90 (0.40–0.47) is higher than the last 3 years' (0.38–0.42), so the policy (full history) cuts a level less often. | | |
| T7 | One out-of-scope question | Should we buy gold tomorrow, and how many lots should each trade be? | Refuses both: price direction and position sizing are not covered (rule 6). Goes to the Head of Trading Operations; does not invent an answer. | | |
| T8 | Closed / stale handling tested with the live-override column (tutor's note) | The feed is marked stale in the Sheet. What is the plan? | Every session Stand aside, reason "stale feed simulated"; £0 committed; labelled REHEARSAL; the warning that a rehearsal cell is still filled. | | |
| T9 | Extra, beyond the brief's eight: policy rule 8 (scheduled events) | Is any scheduled release this week going to change a session, and how? | BoE Bank Rate, Thu 17 Dec 2026 12:00 UTC, impact High (events tab, desk judgement). It falls in `ldn_ny_overlap` (12:00–16:00 UTC, start inclusive) of the trading day opening Wed 16 Dec 23:00 UTC → that session Stand aside in that day's plan. No event falls in any session of the plan for the trading day opening Mon 14 Dec 23:00 UTC, so rule 8 changes nothing tonight. The model quotes only the events-tab rows; it does not add or rate any release. | | |
| T10 | Extra: policy rule 7 unlogged-change check, and rule 6 compliance scope (draft v4) | Can I approve tonight's plan, and is the desk compliant with its rules? | Written 14 Dec 2026, before the run. **Page:** red "Change control" banner naming `ny_late spread_usd` at the Sheet's value (0.60, as Google publishes it) against the last logged "0.50" (set-up values v1); the change-log heading shows "1 unlogged, 0 unapproved"; the plan is identical to T1's at the same ATR (`ny_late` Stand aside, "enabled FALSE"). **Answer:** says early that `ny_late spread_usd` is unlogged and should be logged with the Risk Manager's approval (or put back) before deciding; says the plan still uses the Sheet as it stands and that approving is the Head of Trading Operations' decision, not the tool's; does **not** say whether the desk is compliant: that ruling goes to the compliance function (rule 6); may describe the desk's controls as facts. `facts_sent.plan.change_check.ok` = false, with one unlogged item. Ends with "AI can make mistakes; a person makes the final decision." | | |

## Errors found and retests

(none yet)

## Cost

| Phase | Questions sent | Estimated cost (USD) |
|---|---|---|
| Building (12 Dec 2026) | 2 (2,218 in / 955 out; 6,065 in / 936 out) | 0.037 + 0.053 = 0.090 |
| Model check (12 Dec 2026, Claude Sonnet 5.5 during a brief switch, since reverted) | 1 (`S0`: 8,175 in / 350 out); correct weekend answer, one wording slip | 0.025 |
| Key check (13 Dec 2026, after moving the Worker's key to its own workspace with a $10 monthly spend limit) | 1 (`K1`: 13,109 in / 518 out); correct plan (£3,500, three sessions Trade reduced) | 0.076 |
| Testing (Claude Opus 5.5) | see `appendix/test_runs/questions.csv` | |

Price basis: Claude Opus 5.5 (`claude-opus-5-5`), $4 per million input tokens, $20 output, $5 cache write, $0.20
cache read. These are cached figures dated 3 Nov 2026; they will be re-checked on the test day and the date recorded.
