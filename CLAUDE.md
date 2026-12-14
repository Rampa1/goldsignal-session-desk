# GoldSignal Session Desk: Final Project

Read this file first in every session. The full brief and the tutor's feedback are in `reference/`.

**Deadline: 23:59 Thursday 17 December 2026.** The work is planned one day at a time (see "Day plan").

## Hard rules

1. **Never touch the existing GoldSignal Portal** (a separate claude.ai artifact). This project is a new, separate tool. Portal ideas or code may be copied in; nothing is ever sent back to it.
2. **No key in any file in this repository, or in any page source.** The Twelve Data key and the Anthropic key live only as Cloudflare Worker secrets (`npx wrangler secret put ...`). Local development keys go in `worker/.dev.vars`, which is git-ignored. Check `git diff --cached` for anything key-like before every commit.
3. **Never cut rows to make a tool cope.** Work on the full 15-minute file. Every deliberate filter is a preparation step, logged with row counts and totals before and after.
4. **Code computes, the model explains.** The page and the Worker fetch data and apply the policy in code. Claude Opus 5.5 receives only the computed results plus the policy text, never raw rows.
5. **The raw data is never committed** (the 1-minute file alone is 348 MB). `data/raw/` is git-ignored.
6. This is Windows with PowerShell. Use PowerShell syntax in commands and `py` (or `python`) for Python.

## The project in one breath

A decision-support page on GitHub Pages for the **Head of Trading Operations** of a typical small UK proprietary trading desk. The desk is fictional and trades gold (XAU/USD) scalps on paper only. By **22:45 London time each evening**, the page recommends a plan for the trading day that opens at 23:00 UTC. For each of 7 trading sessions it says **Trade full / Trade reduced (half size) / Stand aside**, and it splits a **£10,000 daily risk budget** between them. A person makes the final decision.

## Units: 7 sessions (Sheet rows)

Fixed UTC windows; the start is inclusive and the end exclusive. A bar is assigned by its UTC open time.

| session_id | UTC window | risk_full_gbp | Clean 15-min bars |
|---|---|---|---|
| asia_early | 23:00–01:00 | 1000 | 42,917 |
| tokyo | 01:00–07:00 | 1500 | 128,200 |
| london_open | 07:00–09:00 | 2000 | 43,518 |
| london_mid | 09:00–12:00 | 2000 | 65,146 |
| ldn_ny_overlap | 12:00–16:00 | 3000 | 87,756 |
| ny_pm | 16:00–21:00 | 1500 | 102,158 |
| ny_late | 21:00–23:00 | 0 (enabled FALSE; daily break and rollover) | 19,349 |
| **Total** | | **11,000** | **489,044** |

## Big dataset

- Kaggle: *XAU/USD Gold Price Historical Data (2004–2026)*, uploaded by novandraanugrah. https://www.kaggle.com/datasets/novandraanugrah/xauusd-gold-price-historical-data-2004-2024
- Licence: **CC0: Public Domain**. Original price source: **not named** (checked on Kaggle's dataset record 12 Dec 2026: version 11, last updated 1 May 2026; the description still says "2004 to Feb 2025") → stated as a limit. `archive.zip` downloaded 6 Dec 2026.
- `data/raw/archive.zip` holds 9 CSV files. They are **semicolon-separated**: `Date;Open;High;Low;Close;Volume`, with dates as `YYYY.MM.DD HH:MM`.
- Main table: `XAU_15m_data.csv`, 494,235 rows, 11 Jun 2004 to 30 Jan 2026.
- **Time zone (hybrid rule, decided 12 Dec 2026):** server time before 2020-10-25 = New York + 7 h (subtract 7 h, localise to America/New_York, convert to UTC). From 2020-10-25 = UTC+2 with **EU** summer time (localise as Europe/Athens). Evidence (notebook §2): all 354 server-hour-00 bars fall in US/EU DST-mismatch weeks from Oct 2020 onward and are the 18:00 NY reopen, not the break; checked against Twelve Data 1h bars (11 Feb vs 18 Mar 2025). The original "NY + 7 throughout" rule wrongly dropped those 354 bars and mis-timed 8,186 gap-week bars.
- **Cleaning (preparation steps):** 3a drop bars in New York closed hours (17:00–18:00, Friday after 17:00, Saturday, Sunday before 18:00): **0** under the hybrid rule (kept as a guard). 3b drop the 5,191 flat bars where O=H=L=C. Result: **489,044 rows**. (The old 488,691 = NY+7 rule, 354 closed + 5,190 flat after step 3a.)

## Decision Policy (draft v2; the notebook sets the thresholds)

1. **Who decides, and by when.** The Head of Trading Operations approves or refuses the plan by 22:45 London for the trading day opening at 23:00 UTC. A re-check before a later session may lower its level, never raise it (computed as min(level at 22:45, level now)). With no approval, every session is Stand aside.
2. **The numbers that count.** The metric is ATR(H1) (14-period Wilder) as a % of price, against each session's own history. A **zone reversal** is a touch of an H1 zone from its approach side after which price moves 1 × ATR(H1) away from the zone within the next 48 fifteen-minute bars, before any 15-minute close more than 0.25 × ATR(H1) through it. H1 zones come from confirmed 3/3 fractal swings, as in the portal method. Hit rate = reversals / touches, by the session of the touch, shown as the *session reversal rate under the desk's rule* (the placebo check found no zone edge over random levels; insight register 1). A session qualifies only if its hit rate ≥ `min_hit_rate` and its typical 15-minute range ≥ 4 × `spread_usd`. P90 and P97 are computed over **both** histories: the full file, and the last 3 years (Feb 2023–Jan 2026). The insight register records which one the policy uses.
3. **The live source.** Twelve Data's live ATR(H1) % against the session's percentiles: ≤ P90, the level stands; > P90, it drops one level; > P97, it is Stand aside. Every session is Stand aside, with the reason and the last quote's time and age shown, if the market is closed (the planned trading day has no trading, e.g. the weekend) or the newest closed H1 bar is more than 2 hours of open market old. The scheduled daily break is not "closed": during it the plan uses the newest closed bar.
4. **Rehearsal columns and notes.** `live_override` takes a number, which replaces live ATR % for that row, or the word `stale`, which simulates a stale feed for the whole plan. `risk_budget_override` replaces `risk_full_gbp`. Every answer that used them is labelled a rehearsal. A note starting `STOP` forces Stand aside; one starting `CAP` limits the row to Trade reduced; any other note is shown but changes nothing. `enabled` FALSE means always Stand aside.
5. **The limited resource.** £10,000 a day. Trade full takes `risk_full_gbp`; Trade reduced takes half. Sessions are funded in order of hit rate; a tie goes to the lower spread / typical range. A session that does not fit at full size gets half if half fits, otherwise Stand aside, marked "budget used".
6. **Not covered** (reworded in draft v4, 14 Dec): individual entries, position sizing within a session, price direction, unscheduled news (Head of Trading Operations); capital questions (risk committee); compliance **rulings**, i.e. whether a trade, limit or report meets the rules (compliance function). The tool **carries out** the desk's compliance controls (written policy, approved and logged changes, the unlogged-change check, rehearsal warnings) but does not judge compliance. Trade direction and capital approval were evaluated and kept out (14 Dec): the placebo check shows no zone edge, a direction test needs a P&L backtest on real costs (dropped), and capital approval must stay with people.
7. **Change control** (the Two Sigma lesson). Only the Head of Trading Operations changes thresholds, and the Risk Manager approves. A `change_log` tab records `change_date, session_id, field, old_value, new_value, reason, changed_by, approved_by`. Rehearsal values are cleared after use, and the clearing is logged. The tool warns if a rehearsal cell is still filled when the real decision is asked for. **Unlogged-change check (draft v4):** `changeCheck` in `policy.js` compares `start_utc, end_utc, risk_full_gbp, min_hit_rate, spread_usd, enabled` in the sessions tab with the last logged `new_value` (`field` = exact column name; `session_id` one, `all`, or `a; b`), else the set-up values in `docs/js/sheet_baseline.js` (= `sheet/sessions.csv`, test-enforced); flags unlogged values, blank `approved_by`, missing/unknown rows. Warning only, no level changes. Notes and rehearsal columns are excluded. Limit: an edit in both tabs passes.

## Google Sheet

- `sessions` tab, 11 columns: `session_id, session_name, start_utc, end_utc, risk_full_gbp, min_hit_rate (0.50), spread_usd, enabled, notes, live_override, risk_budget_override`. Spreads by session: 0.40, 0.35, 0.30, 0.30, 0.25, 0.30, 0.50. Values are fictional, and the page says so.
- `change_log` tab, with the columns above.
- Published to the web as CSV; shared view-only.

## Architecture

- **Page:** GitHub Pages, served from `docs/` on `main`. It reads the Sheet CSV, `docs/data/session_summary.json` and the Worker at every question, and shows the source and timestamp beside every number. It carries the line "AI can make mistakes; a person makes the final decision", and answers out-of-scope questions honestly.
- **Worker** (Cloudflare, in `worker/`): fetches Twelve Data XAU/USD 1h bars and the quote, with a 60-second cache. It sends the computed results and the policy to the Anthropic API, model **`claude-opus-5-5`** (Claude Opus 5.5). It keeps secrets `TWELVEDATA_API_KEY` and `ANTHROPIC_API_KEY`, and allows CORS only from the github.io origin.
- **Twelve Data free plan:** 8 credits a minute, 800 a day.
- **Notebook** (`notebook/analysis.ipynb`): rerunnable end to end, with outputs saved. It writes `docs/data/session_summary.json` and a CSV copy.

## Suggested repository layout

```
CLAUDE.md
reference/        brief PDF, feedback PDF, proposal v2 export
data/raw/         archive.zip and extracted CSVs (git-ignored)
notebook/         analysis.ipynb, requirements.txt
docs/             GitHub Pages site: index.html, app.js, data/session_summary.json
worker/           Cloudflare Worker: src/index.js, wrangler.toml, .dev.vars (git-ignored)
appendix/         insight register, metric card, checks, change test, test log, AI-use log
```

## Day plan

- **Sat 12:** the notebook. Load the data, convert to UTC, clean with counts before and after, assign sessions, write the metric card, count zone reversals, build the summary over both histories, write 5+ insights (including the dollar-range trap that misleads at face value), run 3 checks (one independent), and the controlled change test (predict first). Gate: summary frozen.
- **Sun 13:** create the Sheet. Set up the repo and Pages, the Worker with secrets, and the page reading all sources. Gate: works on another device with no key.
- **Mon 14:** all 7 policy rules in code, the budget split, the stale/closed handling, the rehearsal warning and the source labels.
- **Tue 15:** test log of 8 questions (see the brief), including rehearsal runs with both override columns, a `stale` run, a live number checked in a browser, a big-data figure recomputed another way, cost per answer, and question counts.
- **Wed 16:** deck (a title plus 6–8 slides, DataStory steps), technical appendix, memo (500–700 words, 2+ public sources).
- **Thu 17:** case study (SEC v Two Sigma: press release 2025-15, 16 Jan 2025, second body paragraph; order https://www.sec.gov/files/litigation/admin/2025/34-102207.pdf, quote the paragraph). Handover note. Submit.

## Progress (resume here)

**Sat 12 Dec, session 1, paused mid-Day-1.**

Done:
- Folders created; reference files moved into `reference/`; `archive.zip` and its 9 CSVs in `data/raw/`. `.gitignore` written. `.venv` (Python 3.13, pandas 3.0) set up from `notebook/requirements.txt`. No git repo yet, nothing committed.
- `notebook/analysis.ipynb` §1–7 runs end to end, outputs saved: load, hybrid UTC conversion with evidence (incl. Twelve Data cross-check), cleaning log, sessions, metric card + H1 ATR, re-check of the proposal figures, zone reversals + qualification test.
- The notebook is generated by `notebook/tools/build_analysis_nb.py` (run: `.\.venv\Scripts\python.exe notebook\tools\build_analysis_nb.py notebook\analysis.ipynb`, then from `notebook\`: `..\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace analysis.ipynb`). Edit the generator and regenerate, or edit the notebook directly and stop using the generator; don't mix the two.

Decisions made by the user (12 Dec):
- Clock rule: **hybrid** (see Big dataset).
- Zones: 3/3 strict fractal on H1; band = body edge to wick extreme; confirmed at close of 3rd bar after the swing; **first touch only**, zone expires 120 H1 bars after going live; ATR from the last closed H1 bar; outcome window = touch bar + 47; reversal and failure in the same bar = failure.
- Typical range = **median 15-min High−Low over the last 3 years** (Feb 2023–Jan 2026).

Results so far (hit rate full / last 3 yrs): asia_early 0.482/0.466, tokyo 0.493/0.492, london_open 0.501/0.520, london_mid 0.537/0.481, ldn_ny_overlap 0.611/0.572, ny_pm 0.495/0.482, ny_late 0.493/0.467. 20,768 touches. Range test fails only ny_late ($1.44 < $2.00). Qualify: full = london_open, london_mid, overlap; last 3 years = london_open, overlap. Support 0.560 vs resistance 0.504.

**Sat 12 Dec, session 2.** Notebook §8 (P90/P97) and §9 (writes `docs/data/session_summary.json` + `.csv`, version 1.0, `policy_history` still null) added via the generator; full run takes about 20 s.
- ATR% P90 / P97, full: 0.40–0.47 / 0.56–0.67; last 3 yrs: 0.38–0.42 / 0.54–0.58 (lower, because ATR% was quiet in 2017–19 and 2023). 2026 median ATR% 0.44; last bar in file (30 Jan 2026) 2.18%.
- Live check, 12 Dec 2026 via Twelve Data: ATR% ≈ 0.52 (Fri 11 Dec, 21:00 UTC), above every session's P90 in both histories and below every P97 → today's policy would drop every session one level.
- **Twelve Data feed facts for the Worker (Day 2):** the 1h clock is UTC+11 in Dec (Australia/Sydney-like; the NY 17:00 break shows as a near-flat 09:00 bar, not a missing one). Over the weekend Twelve Data keeps printing near-flat synthetic bars (range ≈ $0.2), so the "newest bar > 2 h old" test will NOT detect a closed market: detect the weekend/break by the clock in code, and drop flat/closed-hour bars before computing ATR, as the notebook does.

- **Decision (12 Dec): policy history = FULL file** (hit rates and ATR% P90/P97). `policy_history: "full"` in the JSON.
- §10 change test min_hit_rate 0.50→0.55 (prediction written first): full history qualifies {london_open, london_mid, overlap} → {overlap}; committed £7,000 → £3,000. **Both predictions matched.**
- §11 Check 1 (independent): ATR% percentiles recomputed from `XAU_1h_data.csv` agree within 0.0013 pp; 98.86% of common hours have identical H/L/C. Check 2: hand-worked touch (overlap, resistance, 7 Jan 2025 13:45 UTC, reversal) printed with server times.

- §11 Check 3 placebo (method approved; touch loop refactored into `run_touches`, real counts unchanged at 20,768): zones shifted 1–3 ATR, 5 seeds. **Placebo hit rate is HIGHER than real**: all sessions 0.563 vs real 0.532. Full history, real − placebo: overlap +0.005 (0.8 SE), ny_pm −0.003, ny_late +0.002, london_mid −0.036, london_open −0.074, tokyo −0.038, asia_early −0.029. Session ordering in the placebo is the same (overlap 0.606 highest). So hit rate measures how the outcome rule behaves in each session, not zone skill.
- **Decision (12 Dec): keep hit rate as rule 2's qualifier, relabelled "session reversal rate under the desk's rule", and disclose the placebo result** on the page, memo and deck. Zone definition NOT changed afterwards (no data snooping).
- `appendix/insight_register.md` written: 7 insights (1 placebo/lead, 2 dollar-range trap, 3 clock rule, 4 history choice/london_mid, 5 support vs resistance, 6 live ATR above every P90, 7 Twelve Data weekend filler bars).
- §12 freezes the summary: `docs/data/session_summary.json` v1.0, `frozen: true`, `policy_history: "full"`, `hit_rate_label`, `hit_rate_limit`, placebo rate per session. 48 cells, clean run (no errors/warnings). Note `built_utc` changes on every rerun; the figures do not.

**Day 1 gate PASSED (12 Dec): summary frozen.** Any figure change from now = new `summary_version` + reason.

**Sat 12 Dec, session 3: Day 2 started early.**
- Repo: https://github.com/Rampa1/goldsignal-session-desk (public, user-approved), Pages from `main` `/docs` → https://rampa1.github.io/goldsignal-session-desk/. `reference/` is git-ignored (decision: tutor feedback not published).
- Worker (`worker/`): `src/market.js` (NY-clock closed test, open-market-minutes staleness, cleaning, Wilder ATR; `npm test` passes, matches 0.526 % for Fri 11 Dec), `src/index.js` (`/health`, `/live` with 60 s cache / 10 min when closed, `/ask` → Claude `claude-opus-5-5`, effort medium, server-side fallbacks "default", returns usage + cost estimate + `facts_sent`), `src/prompt.js` (system prompt = policy text + answer rules), `src/csv.js`. Twelve Data called with `timezone=UTC`. Quote's `is_market_open` is TRUE at weekends → ignored. Prices in `wrangler.toml` vars ($4/$20/$5/$0.20, cached 3 Nov 2026 – re-check on the test day). Local run verified with key-free `.dev.vars` (CORS refusal, stale fallback, SDK reached).
- Page (`docs/`): reads Sheet CSV, summary JSON, Worker `/live`; source + time on every figure; rehearsal banner; stale/closed banner; ask box showing model, tokens, cost, and exactly what the model received; change_log table. `docs/js/config.js` holds the public URLs (Worker + Sheet still empty).
- `sheet/sessions.csv`, `sheet/change_log.csv`: templates to import into the Google Sheet.
- `plan: null` in `/ask` for now: the policy engine is Day 3 (put it in one shared module used by page and Worker).

Worker deployed: https://goldsignal-session-desk.jeynah.workers.dev (set in `docs/js/config.js`). Both secrets set by the user (12 Dec). Sheet `sessions` tab published and wired into page + Worker; first live `/ask` worked (weekend → all Stand aside, quoted sources; 2,218 in / 955 out tokens, 1,806 cache write, est. $0.037). Live ATR 0.5191 % (bar 21:00 UTC Fri 11 Dec, 500-bar window). change_log CSV wired into the page (its published link has a different spreadsheet id from sessions: possibly two separate files; ask). **Day 2 gate PASSED (12 Dec): user confirmed the page works on their phone with no key.** Mobile layout added: below 760 px every table becomes labelled cards (each value keeps a "· Sheet / · Summary / · Twelve Data" source label); verified with DevTools device emulation at 360/375/390/430 px (no horizontal overflow). Pages caches CSS/JS for 10 min.

**Decisions (12 Dec, Day 3 start):**
- **Daily break is not "closed"** (the 22:45 London decision always falls in the NY 17:00-18:00 break): during the break the plan uses the newest closed H1 bar. "Closed" = the planned trading day has no trading (weekend); stale = newest closed bar > 120 open-market minutes old.
- **Sunday evening plan for Monday uses Friday's last bar** (staleness counts open-market minutes). Asked on Friday night/Saturday, the next 23:00 UTC open is not a trading day -> all Stand aside "market closed".
- **live_override "stale" in any row = whole plan stale** (rule 3 for every session), labelled rehearsal.
- **Re-check = min(level at the 22:45 London decision, level now)** for sessions not yet started; the decision-time level is recomputed from the Twelve Data bars as at 22:45 London (no storage). Started/finished sessions keep the decision-time level.

**Day 3 done (12 Dec, early):**
- `docs/js/clock.js` (shared clock: NY closed hours, trading day = 24 h from 23:00 UTC, `isTradingDay` = open at 02:00 UTC, 22:45 London deadline) and `docs/js/policy.js` (`buildPlans` -> `current_day` re-check + `next_day` decision). Order per session: enabled -> qualify (Sheet min_hit_rate/spread vs summary) -> trading day? -> stale (rehearsal "stale" = whole plan) -> ATR vs P90/P97 (live_override number replaces live ATR for that row, even if the feed is stale) -> notes STOP/CAP (uppercase prefix) -> budget in reversal-rate order (tie: spread/range). Re-check = min(22:45 level, now level) for upcoming sessions; started ones keep the 22:45 level.
- Worker imports the same module; `/live` adds `atr_series` (72 closed bars) and status `break`; `/ask` sends `plan` (series stripped). Prompt updated with the decisions.
- Page: "Tonight's plan" and "Running trading day: re-check" panels (level, risk, status, reasons, budget bar, approval line, rehearsal warning); inputs table kept below.
- Tests: `npm test` in worker/ = market + 10 policy scenarios (7,000 calm / 5,000 at 0.42 % / 1,500 at 0.60 % / weekend / Sunday-from-Friday / re-check lowers & never raises / stale rehearsal / override number / risk override / STOP-CAP / min_hit 0.55 -> 3,000 / stale feed / break).
- Live check: simulated Sunday-noon plan from the real feed (ATR 0.519 %) = london_open, london_mid, overlap all Trade reduced, GBP 3,500. A live `/ask` explained the weekend Stand aside from the reasons (6,065 in / 936 out tokens, est. $0.053).

**Model (12 Dec, user):** briefly switched to Claude Sonnet 5.5 (one check question `S0`, $0.025, correct answer with one wording slip), then **switched back to Claude Opus 5.5** the same evening. The brain stays `claude-opus-5-5`; all test questions run on Opus 5.5 (about $0.05-0.06 each, $0.40-0.50 for the 8).

**Decision (12 Dec, user): run the Day 4 tests on Monday 14 Dec evening**, when the live ATR is fresh. Start about 20:00 UTC (= London) so all 8 questions, the two rehearsal edits (published CSV can lag ~5 min) and the clearing are done before the 22:45 London deadline; after 22:45 the plan for that day switches to decided/re-check mode. Day 4 prep is done: `appendix/test_log.md` (questions, rehearsal cells, expected answers), `appendix/checks/expected_plan.py` (independent Python policy; run it before each plan question), `appendix/checks/ask.py` (sends + logs), `appendix/checks/independent_recount.py` (stdlib recount, all match). Summary v1.1 (context fields only, no v1.0 figure changed).

Tutor feedback traced comment by comment in `appendix/feedback_trace.md` (12 Dec): 7 of 10 done; still to do: Sheet data dictionary doc (Day 5), handover pointer to change_log (Day 6), Two Sigma quote with paragraph (Day 6).

**Session 4 ended (Sat 12 Dec, ~19:00 UTC). Resume in session 5 here.** All work committed and pushed (last: ab2124f); Worker live on Claude Opus 5.5.
Session 5 options, in order: (a) Day 5 work, which needs no market: deck, technical appendix (incl. Sheet data dictionary with UTC windows + "exactly one session" check, Decision Policy page, architecture picture, brain/price/key section, AI-use log), memo; (b) Day 4 tests Mon 14 Dec from ~20:00 UTC (user edits the Sheet and takes screenshots; run `expected_plan.py` before each plan question, then `ask.py`); (c) Day 6: Two Sigma case study, handover note (point to change_log). Still open: change_log may sit in a separate spreadsheet (ask the user); recommend an Anthropic Console spend limit.

**Session 5 (Sat 12 Dec, from 21:35 UTC):**
- **Decision (user): Twelve Data stays, page unchanged, terms disclosed as a limit.** Terms (updated 28 Nov 2026): the free Basic plan is "for personal or internal use"; public display "needs a business plan" (pricing FAQ; terms §2.3(l), §2.2(b),(e)). No attribution line required. Recorded in the appendix (A1); the memo must mention it (a real desk needs the business plan). Grow ($29/mo) does NOT fix it (internal display only); cheapest external-display plan = Venture $149/mo ($124 yearly), XAU/USD coverage unconfirmed. **User decision: keep the free plan.** Deck format: **PDF** (user, 12 Dec).
- Opus 5.5 price re-checked 12 Dec 2026 (platform.claude.com pricing): $4 in / $20 out / $5 cache write 5 min / $8 1 h / $0.20 cache read; unchanged.
- `appendix/technical_appendix.md` written (A1-A13): source records, Sheet data dictionary (UTC windows + exactly-one check), metric card, final Decision Policy, prep steps with totals, checks + change test, architecture (mermaid), brain/key, AI-use log. Still to fill: A10 test results (Mon), A11 case study (Day 6).
- SEC sources read and quoted with locations in `appendix/case_study_sources.md`: order 34-102207 (16 Jan 2025, 13 pp.) ¶2 p.2 (unfettered access, changes "without review or approval"), ¶3 p.2 (Modeler A, 14 live models, Nov 2021-Aug 2023, undetected), ¶4-5 p.3 (no written policies; s.206(2), 206(4), Rule 206(4)-7); press release 2025-15 second paragraph opening quoted; $90m penalty, $165m repaid.
- Deck: `deck/build_deck.py` -> `deck/deck.html` -> `node deck/print_pdf.mjs` (Edge on port 9333) -> `deck/GoldSignal_Session_Desk_deck.pdf`. Title + 8 slides. Slide 7 screenshot `deck/assets/plan.png` (retake for the Monday plan / after the tests); `deck/assets/live.json` = /live at build.

- Memo: `memo/memo.md` (620-word body, 500-700 required) -> `py memo/build_memo.py` -> `node memo/print_memo.mjs` -> `memo/GoldSignal_memo.pdf` (2 A4 pages). Sources: SEC order + press release, Twelve Data terms, Anthropic pricing, Kaggle. Update the cost line after Monday's tests if the measured per-answer cost differs.

- **Softened (user, 12 Dec):** memo + deck now say "risk discipline, not a profit claim"; pilot scorecard defined (log plan + next-day session range; pass if cut sessions were more volatile than full ones); "free tiers" claim removed. Memo body 686 words.
- **Backtest (user approved brake test; user then said "Do not invent trade or numbers" -> P&L proxy DROPPED):** notebook §13, walk-forward thresholds (earlier years only), 5,240 trading days 2006 - Jan 2026, 34,911 session-days. Cut class median range 1.69x usual, aside 2.29x, normal 0.88x (wide-day share 29.9 % / 63.4 % / 4.9 %), monotonic in all 6 sessions. Plan puts 5.1 % of risk on wide days vs 8.8 % always-full, 12 % less total risk, but full size on 40.2 % of 1,358 wide days. Predictions (words only) all held. Insight 8 added; appendix A7 row 7; deck slide 6; memo "Backtest" paragraph. Frozen summary unchanged (verified).
- **Data holes found:** vendor 15-min file (and 1h file) has no bars 13 Sep - 14 Oct 2025 and 13 - 22 Jan 2026. Recorded as a limit (insight register, appendix A6). No figure changed. Also fixed: pandas 3 timestamp-unit bug in the first §13 draft (hung the run).
- **Pilot scorecard approved (user, 12 Dec):** from §13 Part C (200 four-week blocks). Pass/fail: M1 cut-day median range > 1.00x usual (needs >= 5 cut session-days; held in 88 % of 66 testable blocks), M4 decided by 22:45, M5 no rehearsal left, M6 changes logged. Information only: M2 cut > full (81 %), M3 plan wide-day share <= always-full (77 %). A fail = review; a second fail in a row = refuse. In appendix A5, memo, deck slide 9.
- Notebook now 58 cells, runs clean (no errors, no warnings) in about 1 minute.

**Session 6 (Sun 13 Dec, from ~00:00 UTC):**
- **Rule 8, scheduled events (user decision 13 Dec):** Sheet `events` tab (`event_date_utc, event_time_utc, event, country, impact, source, entered_by`), template `sheet/events.csv`. In `policy.js`: an event in a session window -> High = Stand aside, Medium = at most Trade reduced, Low = shown; applied after notes, before budget; never raises; bad rows listed and ignored; tab configured but unreadable -> all Stand aside; not configured -> rule 8 not applied and the plan says so. Page section + banners + source row; Worker `getEvents` (var `SHEET_EVENTS_CSV_URL`, empty until the user publishes the tab), prompt rule 8 (model never adds or rates events). 10 new policy tests pass. Policy label "draft v3".
- Events tab published by the user (13 Dec, its own spreadsheet id) and wired into page + Worker (deployed). Check: Thursday 17 Dec plan at calm ATR = overlap Stand aside for the BoE decision (High), committed £4,000. Event-impact test (which releases widen gold sessions) in progress: official dates reachable from the Fed, ECB, BoE and BEA; BLS (jobs, CPI) blocks scripts, and ALFRED times out.

- **Event test (notebook §14, user-approved method, 13 Dec):** dates from official pages only, built by `notebook/tools/build_event_dates.py` -> `data/events/release_dates.csv`. Raw pages are in `data/raw/events/{bls,fed,ecb}`: BLS pages saved by the user, because bls.gov blocks scripts; BLS time = standard 8:30 ET; FOMC time from each statement, 2016 on, earlier "immediate release" used as a check only; ECB = press-conference time from each release. BoE and BEA not tested (no complete date list). Results: FOMC ny_pm 2.43x -> High; US jobs report overlap 1.46x -> Medium; ECB 1.06x and CPI 1.05x -> Low. The CPI prediction failed. The brake had cut 4-10 % of event days; rule 8 covers 45/546 (8 %) of wide full-size days. Insight 9, appendix A7 row 8. Summary unchanged. Notebook 62 cells; §14 also writes `data/events/event_test_results.csv`, read by the deck. Deck slide 6 now "The brake is on today, but it cannot see scheduled releases" (thresholds chart + event chart); still title + 8 slides.
- **Events tab filled (13 Dec, user imported `sheet/events.csv`):** 14 rows, all readable, no duplicates, identical to the template: BoE Bank Rate 17 Dec 2026 12:00 UTC High (desk judgement, untested); FOMC 27 Jan 2027 19:00 UTC High (Fed calendar); all 12 US jobs reports of 2027 Medium (from the BLS schedule page saved by the user, `data/raw/events/bls/Schedule of Releases for the Employment Situation.html`; 13:30 UTC in winter, 12:30 UTC in US summer time). change_log tab: 3 rows (set-up, FOMC High, jobs report Medium), duplicate removed, identical to `sheet/change_log.csv`.
- Deck slide 6 now includes the event chart (still title + 8 slides). **Memo updated with the event test (13 Dec, user):** 'Scheduled releases' paragraph after Backtest (FOMC 2.4x, jobs 1.5x, CPI/ECB barely moved, brake cut 4-10 %, rule 8); cuts elsewhere, no fact removed except the in-text 'order, paragraphs 2-3' (still in Sources); leaked-key row now names the $10 spend limit. Body 697 words (plain count from 'What the tool changes' to before 'Sources', headings + table included). PDF still 2 pages. To print: start headless Edge with --remote-debugging-port=9333 first.
- **Published-CSV lag:** Google can serve an old copy for a few minutes after a Sheet edit; to check, add `&nocache=<time>` to the URL. On Monday, confirm the page shows the new values before asking each rehearsal question.

- **Page restyled (13 Dec, user request):** dark trading-desk theme in `docs/css/style.css` + a brand mark in `index.html`. No JS or logic change; source labels, disclaimer and mobile cards kept (checked at 1440 and 390 px). Deck slide 7's `deck/assets/plan.png` still shows the old light theme: retake it with the Monday plan.

- **Page footer (13 Dec, user):** "GoldSignal Session Desk · James Anderson Project 2026 · Not Investment Advice". **Header clock (13 Dec, user):** day, date, time and location, e.g. "Sunday 13 Dec 2026 · 03:02 · London" (London kept as the desk clock; the user may want the viewer's local time instead).

**Session 6 ended (Sun 13 Dec, ~03:10 UTC). Resume in session 7 here.** All work committed and pushed; Worker deployed with rule 8 and the events link.
Session 7 options: (a) **Day 4 tests Mon 14 Dec from ~20:00 UTC** (see below). Consider adding a rule 8 question to the test log; the BoE row will act on Thu 17 Dec. (b) Day 6 work, which needs no market: case study appendix A11 (sources ready in `appendix/case_study_sources.md`), handover note (point to change_log and the events tab upkeep: who adds releases, from which official calendars). (c) Optional: event test in the memo (needs a cut elsewhere), and a rule 8 line in the memo's "what would reverse this".

**Session 7 (Sun 13 Dec, from ~06:30 UTC):**
- **Case study A11 written** (technical appendix): press release 2025-15 second paragraph and order ¶2-¶4 quoted, re-checked word for word against the order text; controls table; three honest gaps (change_log is manual and an unlogged edit is not detected; approval is a name in a cell; one owner holds everything). Test count stated exactly: 25 policy scenarios, 43 assertions (+26 market assertions).
- **Handover note** `appendix/handover_note.md`: evening routine, weekly events-tab upkeep (official calendars, ratings, UTC times), change_log rule, four-week scorecard, keys and costs, where things live, limits. Events tab **still needs** the remaining 2027 FOMC meetings and 2027 BoE dates (not entered; only from official calendars).
- **Page sections folded (13 Dec, user):** always visible = banners, Live market, Tonight's plan, tonight's events, Ask. Click-to-open with a one-line summary = Running day re-check, Inputs by session, All upcoming events, Change log, Sources and limits. HTML/CSS/app.js only, policy unchanged. **On Monday, open the relevant sections before each test screenshot.**
- **2027 FOMC and BoE rows drafted (13 Dec):** `sheet/events.csv` now 29 rows (all parse); the 15 new rows alone in `sheet/events_2027_fomc_boe_new_rows.csv` for the user to append to the events tab. Fed page (updated 9 Dec 2026) and BoE page (2027 confirmed dates) saved in `data/raw/events/{fed,boe}`; BoE 12pm from the Bank's December 2026 page; UTC via zoneinfo. October 2027 FOMC is listed as "Monetary Policy Strategy Meeting": entered as High; **user confirmed keep High (13 Dec)**. **change_log (13 Dec, ~07:52 UTC):** 4 rows incl. BoE High (desk judgement), identical to `sheet/change_log.csv`; its publish link also broke and was republished, new gid **1061472481** in `docs/js/config.js` (Worker does not read change_log). **Imported and verified (13 Dec, ~07:05 UTC):** 29 rows, all readable, identical to the template. The import broke the old publish link (gid 1644091740 → 400); user republished, new events link gid **759019862** set in `docs/js/config.js` + `worker/wrangler.toml`, Worker redeployed. Lesson: "Replace current sheet" import can break the publish link; a new publish link fails (400/401) for ~1 min first; `&nocache=` returned 400 at that time.
- Feedback trace: all 10 comments done except the live test of comment 8 (Mon 14 Dec).

**Session 7 ended (Sun 13 Dec, ~08:05 UTC). Resume in session 8 here.** Last change: page disclaimer now reads "Prices and history are real (Twelve Data, Kaggle); the desk, its budget, spreads and roles are fictional, and trading is on paper only." (user, 13 Dec). All work committed and pushed; Worker deployed with the new events link. Published links now: sessions gid 1451192424, events gid 759019862, change_log gid 1061472481; all three tabs identical to their `sheet/*.csv` templates (events 29 rows, change_log 4 rows).
Session 8 options: (a) **Day 4 tests Mon 14 Dec from ~20:00 UTC**: open the folded sections before each screenshot; consider a rule 8 question (BoE row acts Thu 17 Dec); retake deck slide 7 screenshot (new dark theme); re-check the Opus 5.5 price that day. (b) Optional: event test in the memo (688/700 words, needs a cut) and a rule 8 line in "what would reverse this"; deck/memo mention of the handover note. (c) Thu 17: final read-through, rebuild deck/memo PDFs, submit.

**Session 8 (Sun 13 Dec, ~21:35 UTC):** T9 added to `appendix/test_log.md` (user approved): extra rule 8 question, expected BoE 17 Dec 12:00 UTC High → overlap Stand aside in the plan for the day opening Wed 16 Dec 23:00; nothing changed by rule 8 in Monday's plan. Run it with the other eight on Monday (`ask.py T9 ...`); add its result to appendix A10.
**Pre-flight passed (13 Dec, 21:45 UTC, no Anthropic call):** Worker `/live` up (status closed, Sun NY; ATR 0.5191 % from Fri 21:00 bar); `expected_plan.py` and the tool's `policy.js` on the same live inputs agree on all 7 sessions for the day opening Sun 13 Dec 23:00 (london_open, london_mid, overlap Trade reduced; £3,500); events tab 29 rows readable, none in that day; `independent_recount.py` output identical to the saved file (11 s); page serves 200. Output kept as `appendix/test_runs/preflight_expected_20261213T214515Z.json`.
**Spend limit (13 Dec, user):** Anthropic Console workspace `goldsignal-session-desk` with a **$10/month** spend limit; the Worker's `ANTHROPIC_API_KEY` is now a key scoped to that workspace. Lesson: `! npx wrangler secret put` stores a bad value (no interactive prompt) → 401; run it in a separate PowerShell window. Check `K1` passed (22:18 UTC, $0.076, plan £3,500 as pre-flight). Old key: user to revoke.

**Rubric check (13-14 Dec, user):** marking rubric saved as `reference/marking-rubric.pdf` (git-ignored). Gaps found and fixed: (1) 'emerging technology's implications' -> appendix **A14** (code computes/model explains, fluent-but-wrong S0, over-trust, one vendor/model + fallback, cost, what leaves the desk, AI in building; evaluation) + deck slide 8 line + handover §5 rule: model/prompt change = change_log + rerun the 8 questions; (2) README rerun steps for a colleague (Kaggle zip into data/raw + extract, venv, run, expected 489,044); (3) deck slide 9: spend limit already set. Still open vs rubric: the 8 tests + A10 (Mon), slide 7 screenshot (Mon), reflection (user, Thu).

**Session 8 ended (Mon 14 Dec, early UTC). Resume in session 9 here.** All work committed and pushed (last: rubric fixes 93c3c68 + this save). Done in session 8: T9 added; pre-flight passed; spend-limited workspace + new key (K1 passed); memo event paragraph (697 words); rubric check and fixes (A14, README, deck 8-9); rubric PDF in reference/. User to do: revoke the old Anthropic key; add the brief PDF to reference/.
Session 9 = **Day 4 tests tonight Mon 14 Dec from ~20:00 London**, all done by 22:45: price re-check -> expected_plan.py -> T1, T2 -> T3 (user sets overlap live_override 0.30 + london_mid risk_budget_override 14000; confirm page shows them; ask; clear + log) -> T4 browser check (key hidden) -> T5-T7 -> T8 (asia_early live_override stale; ask; clear + log) -> T9 -> screenshots with folded sections open + deck slide 7 retake. Then Tue/Wed: A10 + test log results, cost per answer in memo/deck, rebuild PDFs. Thu 17: user's reflection, final rubric read-through, submit.

**Session 9 (Mon 14 Dec, from 15:34 UTC):** user asked whether the tool could approve trade direction and/or capital: evaluated, kept out of scope (see rule 6). **Policy draft v4 (user decision):** rule 6 reworded (compliance rulings vs controls); rule 7 unlogged-change check in `policy.js` + `sheet_baseline.js`; page banner, plan panels, change-log heading; Worker reads change_log (var `SHEET_CHANGELOG_CSV_URL`) and the model gets `plan.change_check`; prompt rules 2, 6, 7 updated. Page's Ask label no longer mentions compliance (user). 9 new test scenarios (12a-12i); test counts now stated as 36 numbered scenarios / 85 assert calls + 24 market (the old "25/43" could not be reproduced). Live Sheet checked: clean. Appendix A2/A5/A11, handover note, memo (body exactly 700 words by the token count that gave 697), deck slides 2 and 8 updated; PDFs rebuilt (memo 2 pages, deck 9). `sheet/change_log.csv` has a new row (v3 -> v4); the user added it to the tab. A paste first turned dates into 13/12/2026 and garbled the reasons (`Â§`, `Ã—`, from copying the CSV as the wrong encoding); the user fixed it and republished: **change_log link now gid 392110280** (page + Worker, deployed 229ba5c). The new link flipped between 200/400/401 for about 3 minutes before it settled. Verified 14 Dec: 5 rows, 0 cell differences from the template, change check clean, live page "Sheet values match the log", all 5 sources read. Published links now: sessions gid 1451192424, events gid 759019862, change_log gid 392110280. **Rubric check of the v4 changes (user, 14 Dec):** T10 added to ppendix/test_log.md (ny_late spread_usd 0.50 -> 0.60 unlogged; expected written first; dry run on live inputs: plan unchanged £3,500, one unlogged item); A12 rows 13-15 added (11/12 reordered); README Sheet line now names events + sheet_baseline.js. Memo (user approved 14 Dec): 10 wording cuts (no fact removed) + risk row 'An unapproved change'; body 690 words; PDF rebuilt, 2 pages.

Next: **Day 4 (Mon 14 evening)**: test log of 8 questions (brief), rehearsal runs with both override columns, a `stale` run, a live number checked in a browser (Twelve Data URL, key hidden), a big-data figure recomputed another way, cost per answer (re-check the Opus 5.5 price that day), question counts. Run it on a weekday so the plan is live. Recommend an Anthropic Console spend limit (the `/ask` origin check does not stop scripted calls).

## Open items

- The Anthropic API price for `claude-opus-5-5`: check it on the day of testing and record it with the date.
- The brief's sixth part = **Reflection, 300–500 words, in the student's own words** (user, 13 Dec): aims and findings; one named check/choice/dead end and what it taught; how AI was directed and checked, with an example; one concrete change for next time. Personal: Claude does NOT draft it and does NOT save anything about it in the repo (user, 13 Dec); guidance given in chat only. Due with the rest on Thu 17.
