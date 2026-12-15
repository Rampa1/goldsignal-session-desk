# GoldSignal Session Desk: technical appendix

Seat: Head of Trading Operations, a typical small UK proprietary trading desk (fictional). It trades XAU/USD scalps on
paper only. Decision: by 22:45 London each evening, for each of 7 sessions of the trading day opening at 23:00 UTC:
Trade full / Trade reduced (half size) / Stand aside, and how the £10,000 daily risk budget is shared. A person makes
the final decision.

| Part | Where |
|---|---|
| Live tool | https://rampa1.github.io/goldsignal-session-desk/ |
| Code and notebook | https://github.com/Rampa1/goldsignal-session-desk |
| Server (Worker) | https://goldsignal-session-desk.jeynah.workers.dev (`/health`, `/live`, `/ask`) |

Contents: A1 source records · A2 Sheet data dictionary · A3 insight register · A4 metric card · A5 Decision Policy ·
A6 preparation steps · A7 checks and the change test · A8 how it fits together · A9 the brain and the key ·
A10 test log · A11 case study · A12 AI-use log · A13 tutor feedback trace · A14 implications of the emerging technology. Handover note: `appendix/handover_note.md`.

---

## A1. Source records

### Big dataset

| Field | Value |
|---|---|
| Name | *XAU/USD Gold Price Historical Data (2004–2026)* |
| Publisher | Novandra Anugrah (uploader, `novandraanugrah`), Kaggle |
| Link | https://www.kaggle.com/datasets/novandraanugrah/xauusd-gold-price-historical-data-2004-2024 |
| Licence | **CC0: Public Domain**, confirmed from Kaggle's dataset record on 12 Dec 2026 (version 11, last updated 1 May 2026) |
| Original price source | **Not named by the uploader.** Stated as a limit. The Kaggle description still says "2004 to Feb 2025"; the 15-minute file runs to 30 Jan 2026. |
| Downloaded | 6 Dec 2026 (`archive.zip`, 103,449,070 bytes; 9 semicolon-separated CSV files) |
| File used | `XAU_15m_data.csv`, 25,608,537 bytes, SHA-256 `a48336b4…3d70b6` |
| Rows × columns | **494,235 × 6** (`Date;Open;High;Low;Close;Volume`), 11 Jun 2004 07:15 – 30 Jan 2026 23:45 (vendor server time) |
| After cleaning | **489,044 rows** (A6) |
| Date field / unit | `Date` (15-minute bar open). Each bar is assigned to one of the 7 sessions, which are the Sheet's rows (A2). |
| Second file (check only) | `XAU_1h_data.csv`, 125,206 rows: used only for independent check 1 (A7) |

### Live source

| Field | Value |
|---|---|
| Publisher | Twelve Data Pte. Ltd., Singapore |
| Address | `https://api.twelvedata.com/time_series?symbol=XAU/USD&interval=1h&outputsize=500&timezone=UTC` and `https://api.twelvedata.com/quote?symbol=XAU/USD` |
| Fields used | time series: `datetime, open, high, low, close` (1h bars) → ATR(H1) % in code; quote: `close`, `timestamp` (last price and its time). `is_market_open` is read but ignored, because it is true at weekends. |
| Updates | Continuously while the market is open; the Worker caches 60 s (10 min while the market is closed) |
| Key | Free Basic plan key, held only as the Worker secret `TWELVEDATA_API_KEY`; the person using the page needs none |
| Limits | 8 credits a minute, 800 a day (free plan). One page load = 2 credits, or 0 if cached. |
| Licence / attribution | Terms last updated 28 Nov 2026 (https://twelvedata.com/terms). No attribution line is required. **Limit, stated openly:** the free Basic plan is licensed "for personal or internal use", and the pricing page says that if data "is shown to … the public … you need a business plan" (also terms §2.3(l), §2.2(b), (e)). This tool is non-commercial coursework for a fictional desk, and the decision taken on 12 Dec 2026 was to keep the page as it is and disclose the limit. A real desk would need Twelve Data's business plan, or an internal (non-public) page. Upgrading to the individual Grow plan ($29 a month) would not help: it is also "internal display" only. The cheapest plan with "External display data access" is **Venture, $149 a month** ($124 billed yearly), with XAU/USD coverage to be confirmed with Twelve Data (pricing pages read 12 Dec 2026). Decision (12 Dec 2026): keep the free plan. |
| How it changes the advice | Rule 3: live ATR(H1) % above a session's P90 lowers its level by one; above P97, Stand aside; a stale feed or a closed market makes every session Stand aside. |

Feed facts found while building (insight 7): Twelve Data keeps printing near-flat bars at weekends, and its quote says
`is_market_open: true` then, so the market state is decided by the New York clock in code, not by the feed.

---

## A2. Sheet data dictionary

Google Sheet, published to the web as CSV and shared view-only. Values are fictional, and the page says so.

### `sessions` tab (7 rows × 11 columns)

| Column | Type | Allowed values | Meaning | Rule |
|---|---|---|---|---|
| `session_id` | text | one of the 7 ids below | Key. Maps one-to-one to `session_id` in `docs/data/session_summary.json`. | all |
| `session_name` | text | | Display name | — |
| `start_utc` | HH:MM | on the hour | Window start (inclusive), UTC | 1 |
| `end_utc` | HH:MM | on the hour | Window end (exclusive), UTC | 1 |
| `risk_full_gbp` | number | ≥ 0 | Risk at Trade full; Trade reduced takes half | 5 |
| `min_hit_rate` | number | 0–1 (0.50) | Minimum session reversal rate to qualify | 2 |
| `spread_usd` | number | > 0 | Assumed spread; the typical range must be ≥ 4 × this | 2 |
| `enabled` | TRUE/FALSE | | FALSE = always Stand aside | 4 |
| `notes` | text | free; prefixes `STOP`, `CAP` | `STOP…` forces Stand aside; `CAP…` limits the row to Trade reduced; other text is shown only | 4 |
| `live_override` | rehearsal | empty, a number, or `stale` | Number: replaces live ATR % for this row. `stale`: whole plan treated as stale. Empty in normal use. | 3, 4 |
| `risk_budget_override` | rehearsal | empty or a number | Replaces `risk_full_gbp` for this row. Empty in normal use. | 4, 5 |

| session_id | UTC window | risk_full_gbp | min_hit_rate | spread_usd | enabled | Clean 15-min bars |
|---|---|---|---|---|---|---|
| asia_early | 23:00–01:00 | 1,000 | 0.50 | 0.40 | TRUE | 42,917 |
| tokyo | 01:00–07:00 | 1,500 | 0.50 | 0.35 | TRUE | 128,200 |
| london_open | 07:00–09:00 | 2,000 | 0.50 | 0.30 | TRUE | 43,518 |
| london_mid | 09:00–12:00 | 2,000 | 0.50 | 0.30 | TRUE | 65,146 |
| ldn_ny_overlap | 12:00–16:00 | 3,000 | 0.50 | 0.25 | TRUE | 87,756 |
| ny_pm | 16:00–21:00 | 1,500 | 0.50 | 0.30 | TRUE | 102,158 |
| ny_late | 21:00–23:00 | 0 | 0.50 | 0.50 | FALSE (daily break, rollover) | 19,349 |
| **Total** | 24 h | **11,000** | | | | **489,044** |

**Every 15-minute bar falls in exactly one session.** A bar belongs to the session containing its UTC open time; the
windows tile the 24 hours with no gap and no overlap. Notebook §4: "bars in exactly one window: 489044 | in none: 0 |
in more than one: 0". The standard-library recount (A7) gives the same per-session counts.

### `events` tab (rule 8; one row per scheduled release)

| Column | Type | Allowed values | Meaning |
|---|---|---|---|
| `event_date_utc` | date | `YYYY-MM-DD` | Release date, UTC |
| `event_time_utc` | time | `HH:MM` | Release time, UTC (convert from the publisher's local time; e.g. 08:30 New York = 13:30 UTC in winter, 12:30 in summer) |
| `event` | text | | Release name as the publisher gives it |
| `country` | text | e.g. US, UK, EA | Issuer |
| `impact` | text | `High`, `Medium`, `Low` | Set by the Head of Trading Operations; a change of impact rating is logged in `change_log` |
| `source` | text | link + date read | The official calendar the row came from |
| `entered_by` | text | | Who entered the row |

Ratings supported by the event test (notebook §14, insight 9): FOMC decision **High**, US jobs report **Medium**,
ECB decision and US CPI **Low**. The Bank of England and the BEA's GDP and PCE releases were not tested; their ratings are desk judgements.

A release at a window's start time belongs to that session (e.g. 12:00 UTC is the overlap, not London mid-morning).
Template: `sheet/events.csv` (one real row: Bank of England Bank Rate decision, Thu 17 Dec 2026, 12:00 UTC, read from
the Bank of England's MPC dates page on 13 Dec 2026).

### `change_log` tab

| Column | Meaning |
|---|---|
| `change_date` | Date of the change (UTC) |
| `session_id` | Row changed, `all`, or a list such as `london_open; london_mid` |
| `field` | Column changed, written exactly as the column name (e.g. `min_hit_rate`): the unlogged-change check (rule 7) matches on it |
| `old_value`, `new_value` | Before and after |
| `reason` | Why (for a rehearsal: the test id) |
| `changed_by` | Must be the Head of Trading Operations for a threshold |
| `approved_by` | Risk Manager |

### Stored summary (`docs/data/session_summary.json`, v1.1, frozen)

One record per session, for both histories (`full`, `last_3y`): zone touches, reversals, session reversal rate,
placebo rate, H1 bars, ATR % P50/P90/P97. Also the median 15-minute range (last 3 years, and full for contrast),
`policy_history: "full"`, median ATR by year, and the support/resistance rates. No raw rows.

---

## A3. Insight register

Eight insights, each with its question, the answer with its number, how it was checked, and what it changes:
`appendix/insight_register.md`. They are: (1) placebo: the zones do no better than random levels; (2) the dollar-range
trap; (3) the vendor clock rule; (4) the history choice and london_mid; (5) support 0.560 vs resistance 0.504;
(6) live ATR above every P90; (7) Twelve Data's weekend filler bars; (8) the brake backtest. Insights 1, 3, 4, 5 and 8 are ones only scale
reveals; insight 2 is the one that would have misled at face value.

---

## A4. Metric card: ATR(H1) as a % of price

| Field | Definition |
|---|---|
| Unit | Percent of price. 0.25 means the typical hourly range is 0.25 % of the gold price. |
| Formula | TRₜ = max(Hₜ − Lₜ, \|Hₜ − Cₜ₋₁\|, \|Lₜ − Cₜ₋₁\|) on H1 bars. Wilder 14: ATR = mean of the first 14 TR, then ATRₜ = (13·ATRₜ₋₁ + TRₜ) / 14. ATR %ₜ = 100 · ATRₜ / Cₜ. |
| Bars | H1 bars built from the cleaned 15-minute bars by UTC clock hour (O first, H max, L min, C last): 124,873 bars |
| Period | Full: 11 Jun 2004 – 30 Jan 2026. Last 3 years: Feb 2023 – Jan 2026. Live: the newest closed Twelve Data 1h bar. |
| Attribution | The session containing the H1 bar's UTC open hour |
| Inclusions | All clean trading hours, including the weekend gap in the true range (as a live feed computes it) |
| Exclusions | Closed-hour and flat bars (A6); the first 13 H1 bars (no ATR yet). Live: incomplete, closed-hour and flat bars. |
| Why % of price | Gold rose from about $384 to about $4,900; dollar ranges are not comparable across years (insight 2) |
| Used for | Rule 2 (P90/P97 per session), rule 3 (live check) |
| Disputes | The Head of Trading Operations owns the definition; the Risk Manager settles a dispute by recomputing it from the notebook; changes go through the `change_log` |

Second metric (qualifier): **session reversal rate under the desk's rule**. A zone reversal is the first touch of a live
H1 fractal zone from its approach side, after which price moves 1 × ATR(H1) away from the zone's near edge within the
touch bar and the next 47 fifteen-minute bars, before any 15-minute close more than 0.25 × ATR(H1) beyond the far
edge. Rate = reversals / touches, by the session of the touch (20,768 touches). The placebo check (A7) shows that this
rate describes the session, not zone skill.

---

## A5. Decision Policy (as applied by `docs/js/policy.js`)

1. **Who decides, and by when.** The Head of Trading Operations approves or refuses the plan by **22:45 London**, for
   the trading day opening at 23:00 UTC. All 7 sessions start after the decision. With no approval, every session is
   Stand aside. A re-check before a later session may lower its level, never raise it: min(level at 22:45, level now).
   A session already started keeps its 22:45 level.
2. **The numbers that count.** A session qualifies only if its session reversal rate ≥ `min_hit_rate` (0.50) **and**
   its typical 15-minute range (median High − Low, last 3 years) ≥ 4 × `spread_usd`. The thresholds are the session's
   P90 and P97 of ATR(H1) %, over the **full** history (both histories computed; insight 4). Levels: **Trade full**,
   **Trade reduced** (half size), **Stand aside**.
3. **The live source.** Twelve Data's newest closed H1 bar gives ATR(H1) %. ≤ P90: the level stands. > P90: one level
   down. > P97: Stand aside. If the trading day has no trading (the weekend), every session is Stand aside "market
   closed", with the last quote's time and age. If the newest closed bar is more than 120 minutes of open market old,
   every session is Stand aside "stale". The daily 17:00–18:00 New York break is not "closed": the newest closed bar
   is used.
4. **Rehearsal columns and notes.** `live_override` = a number replaces live ATR % for that row; `stale` in any row
   makes the whole plan stale. `risk_budget_override` replaces `risk_full_gbp`. Every plan or answer that used one is
   labelled REHEARSAL, and the page warns while a cell is filled. A note starting `STOP` forces Stand aside; `CAP`
   limits the row to Trade reduced; other notes are shown only. `enabled` FALSE = Stand aside.
5. **The limited resource.** £10,000 a day. Full takes `risk_full_gbp`, reduced takes half (full £11,000 / reduced
   £5,500 in total; table in A13). Sessions are funded in order of reversal rate, highest first; a tie goes to the
   lower spread / typical range. A session that does not fit at full size gets half if half fits, otherwise Stand
   aside, "budget used".
6. **Not covered** (reworded in draft v4, 14 Dec 2026, user decision). Individual entries, position sizing within a
   session, price direction and unscheduled news go to the Head of Trading Operations. Capital questions go to the
   risk committee. Compliance **rulings** (whether a trade, limit or report meets the rules) go to the compliance
   function. The tool **carries out** the desk's compliance controls (a written policy, approved and logged changes, the
   unlogged-change check, rehearsal warnings) but does not judge compliance. The tool says so.
7. **Change control.** Only the Head of Trading Operations changes a threshold, and the Risk Manager approves. Every
   change is logged in the `change_log` tab. Rehearsal values are cleared after use, and the clearing is logged.
   **Unlogged-change check** (added in draft v4, 14 Dec 2026, user decision): at every load and every question, code
   compares each policy value in the `sessions` tab (`start_utc`, `end_utc`, `risk_full_gbp`, `min_hit_rate`,
   `spread_usd`, `enabled`) with its last logged `new_value`, or with the set-up value (v1, `docs/js/sheet_baseline.js`
   = `sheet/sessions.csv`) if it was never changed. A difference is shown as "Unlogged change" (banner, both plan
   panels, change-log heading, and in what the model receives); a matching log row with a blank `approved_by` is shown
   as "logged without approval"; a missing or unknown session row is reported too. The warning changes no level: the
   plan uses the Sheet as it stands, and the person deciding sees the warning. Notes and the rehearsal columns are not
   part of this check (notes can only lower a level; rehearsal cells have their own warning). If `change_log` cannot
   be read, the page says the check was not run. Limit: an edit made in both tabs passes; Google Sheets version
   history is the audit trail.
8. **Scheduled events** (added 13 Dec 2026, user decision). The `events` tab lists scheduled releases (central-bank
   decisions, US jobs and inflation figures and similar) with a UTC date and time and an impact set by the Head of
   Trading Operations from an official calendar. An event inside a session's window (start inclusive, end exclusive)
   applies after rules 3 and 4: **High** = Stand aside; **Medium** = at most Trade reduced; **Low** = shown only. An
   event never raises a level; the re-check takes the lower level as usual. Unreadable rows are listed and ignored,
   never guessed. If the tab is configured but cannot be read, every session is Stand aside. The model never adds,
   rates or interprets an event: it explains the rows and the plan's reasons. Unscheduled news stays under rule 6.

Order applied per session: enabled → qualifies → trading day → stale (rehearsal, then feed) → ATR vs P97/P90 →
notes → scheduled events → budget. Freed budget goes to the next session in reversal-rate order.


### Pilot scorecard (approved by the user, 12 Dec 2026)

Ranges come from notebook §13 Part C: the 2006 – Jan 2026 replay cut into 200 consecutive 4-week (20 trading-day) blocks, three qualifying sessions.

| # | Measure over the 4-week pilot | Pass line | Use | Historical range in 4-week blocks |
|---|---|---|---|---|
| M1 | Median actual range of cut / stood-aside session-days ÷ that session's usual range | ≥ 1.00× (judged only with ≥ 5 cut session-days; otherwise "not testable") | **Pass/fail** | P10 0.99×, median 1.49×, P90 2.02×; passed in 88 % of 66 testable blocks |
| M2 | Cut-day median range vs full-day median range | Cut > full | Information | 81 % (95 of 117 blocks with both); likely untestable now, as every session is cut |
| M3 | Plan's share of risk on wide days vs always-full | Plan ≤ always-full | Information | 77 % (154 of 200); often equal, as most blocks cut nothing |
| M4 | Plan approved or refused by 22:45 London | 100 % of trading days | **Pass/fail** | Rule 1 |
| M5 | Rehearsal cells left filled after use | 0 | **Pass/fail** | Rules 4, 7 |
| M6 | Threshold changes logged in `change_log` with approver | 100 % | **Pass/fail** | Rule 7 |

A fail means **review**, not refuse: even a working brake fails M1 in about 1 four-week block in 8. Refuse the plan if M1 fails again in the following review period. 80 of the 200 blocks had no cut day at all.

---


## A6. Preparation steps (notebook §2–3)

**Step 2, server time → UTC (deriving).** The file's clock is the vendor's server time. Rule: before 25 Oct 2020,
New York + 7 h; from then, UTC+2 with EU summer time (Europe/Athens). Evidence: all 354 server-hour-00 bars fall in
US/EU DST-gap weeks from Oct 2020 and are the 18:00 New York reopen; checked against Twelve Data 1h bars on 11 Feb and
18 Mar 2025 (largest close difference $0.46). Effect: 8,186 bars re-timed, all in gap weeks; the old single rule
would have dropped the 354 bars as closed (insight 3).

| Step | Rule | Rows before | Removed | Rows after | Sum of Close before (USD) | Removed | After |
|---|---|---|---|---|---|---|---|
| 3a | Drop bars in New York closed hours (17:00–18:00, Fri ≥ 17:00, Sat, Sun < 18:00) | 494,235 | 0 | 494,235 | 704,555,862.01 | 0.00 | 704,555,862.01 |
| 3b | Drop flat bars (O = H = L = C) | 494,235 | 5,191 | **489,044** | 704,555,862.01 | 2,682,644.90 | 701,873,217.11 |

Step 3a removes nothing after the clock fix but stays as a guard for a new data release. The vendor file has two holes, found by the backtest: no bars from 13 Sep to 14 Oct 2025, or from 13 to 22 Jan 2026 (the 1-hour file has the same holes). Nothing was filled in. The flat bars are mostly from
2004–2006 (4,423 of 5,191). Step 4 (assign sessions) keeps all 489,044 rows: each bar is in exactly one session.

---

## A7. Checks and the controlled change test

| # | Check | Method | Result |
|---|---|---|---|
| 1 | ATR % percentiles | **Independent source:** rebuilt from the vendor's own 1-hour file (`XAU_1h_data.csv`) instead of the 15-minute file | All P90/P97 agree within **0.0013** percentage points; 98.86 % of common hours have identical High, Low and Close |
| 2 | One zone touch by hand | Resistance zone, overlap, touch 7 Jan 2025 13:45 UTC; swing, band, ATR ($5.59), target (≤ 2656.84) and failure line (close > 2666.55) printed bar by bar | Reversal, as the code says |
| 3 | Do zones beat random levels? | **Placebo:** every zone shifted 1–3 × ATR, 5 seeds, same touch code | No. Real 0.532 vs placebo 0.563; the overlap is +0.005 (0.8 SE). The rate is relabelled and the limit disclosed (insight 1). |
| 4 | Headline figures | **Independent tool:** `appendix/checks/independent_recount.py`, Python standard library only (no pandas, no shared code), from the written rules | Rows 494,235 → 489,044; flat 5,191; all 7 session counts; overlap P90 0.4559 / P97 0.6461; median ATR % 2023–2026: **all match** (`independent_recount_output.txt`) |
| 5 | Live ATR | Worker ATR on Twelve Data bars vs the notebook formula (fixture of 11 Dec 2026) | 0.526 % on the fixture; the Worker's `npm test` passes |
| 8 | Which scheduled releases widen gold sessions? (rule 8) | Official release dates (BLS, Fed, ECB; `data/events/release_dates.csv`), session-day ratio as in row 7; cut-offs and predictions fixed first (notebook §14) | FOMC 2.43× → High (ny_pm, which does not qualify today); US jobs report 1.46× → Medium; ECB 1.06× and CPI 1.05× → Low. The brake had cut only 4–10 % of these days; rule 8 covers 8 % of the wide days traded at full size (insight 9). |
| 6 | Policy code | `worker/test/policy.test.mjs` (10 scenarios) and a second policy in Python (`appendix/checks/expected_plan.py`, no shared code) | All pass; both give £3,500 for Monday 14 Dec from Friday's bar |
| 7 | Does the brake work? (backtest) | Walk-forward replay of 5,240 trading days, 2006 – Jan 2026 (notebook §13); thresholds from earlier years only; predictions written first | Cut sessions 1.69× and stood-aside sessions 2.29× their usual range (others 0.88×). The plan puts 5.1 % of its risk on wide days vs 8.8 % always-full, but is still at full size on 40.2 % of wide days. No profit figure: no trade rule exists (insight 8). |

**Controlled change test (notebook §10).** One change: `min_hit_rate` 0.50 → 0.55. **Prediction written first**
(12 Dec 2026): full history, the qualifying sessions shrink from {london_open, london_mid, overlap} to {overlap}, and
committed risk falls from £7,000 to £3,000 (calm market). **Result:** £7,000 → £3,000, both predictions matched.
Explanation: only the overlap's rate (0.611) is above 0.55; london_mid (0.537) and london_open (0.501) drop out. Last
3 years, for contrast: £5,000 → £3,000.

---

## A8. How it fits together

```mermaid
flowchart LR
  HTO([Head of Trading Operations]) -->|opens, asks| PAGE[github.io page<br/>docs/ · policy.js]
  PAGE -->|reads at each question| SHEET[(Google Sheet<br/>sessions · change_log<br/>published CSV)]
  PAGE -->|reads| SUM[(Stored summary<br/>session_summary.json<br/>from the notebook)]
  NB[Notebook<br/>489,044 Kaggle bars] -->|writes once| SUM
  PAGE -->|/live, /ask| W[Cloudflare Worker<br/>same policy.js]
  W -->|key: TWELVEDATA_API_KEY| TD[(Twelve Data<br/>XAU/USD 1h + quote)]
  W -->|reads| SHEET
  W -->|reads| SUM
  W -->|computed plan + policy only<br/>key: ANTHROPIC_API_KEY| AI[Claude Opus 5.5<br/>Anthropic API]
  AI -->|explanation| W --> PAGE
  PAGE -->|plan, sources, times<br/>'a person makes the final decision'| HTO
```

Code computes, the brain explains. The page and the Worker run the same `policy.js` on the same three inputs, so the
plan on screen and the plan Claude explains cannot differ. Claude never receives raw rows; the reply includes
`facts_sent`, exactly what it received. Both keys live only as Worker secrets.

---

## A9. The brain and the key

| Item | Value |
|---|---|
| Provider | Anthropic, Claude API (pay-as-you-go, standard speed) |
| Model | **Claude Opus 5.5** (`claude-opus-5-5`), effort `medium`, `max_tokens` 8,000; server-side fallback (`"default"`) if a request is declined; the system prompt (policy + answer rules) is cached |
| Price (checked 12 Dec 2026, platform.claude.com/docs/en/about-claude/pricing) | $4 / M input tokens, $20 / M output, $5 / M cache write (5 min), $0.20 / M cache read |
| Per answer (measured) | Test day, 13 answers (14-15 Dec 2026): about 13,300-13,600 in / 490-1,410 out tokens each, **about $0.083** on average ($0.072-$0.097), $1.085 in total (A10). Earlier: $0.053 on 12 Dec, before the summary, events and change check were added to the facts |
| Cheaper / dearer brain | Claude Sonnet 5.5 at $2 / $10: about half the cost. A one-question check on 12 Dec cost $0.025 and was correct, with one wording slip; the desk kept Opus. Haiku 5.5 ($0.10 / $0.50) would cost about a tenth of a cent. |
| Where the key lives | Cloudflare Worker secret `ANTHROPIC_API_KEY` (and `TWELVEDATA_API_KEY`), set with `npx wrangler secret put`. In no file in the repository and nowhere in the page source. Local development uses `worker/.dev.vars` (git-ignored, holds no keys). Every commit was scanned for key-like strings. |
| Who may call it | `/ask` answers only requests from the github.io origin (CORS). This stops other websites, not scripts, so a spend limit on the Anthropic account is the real cap. |

---

## A10. Test log

Full log: `appendix/test_log.md` (questions, expected answers written before asking, the tool's answers, match,
errors, cost). Raw replies, including exactly what the model received: `appendix/test_runs/`. Screenshots:
`appendix/screenshots/`.

**How.** The brief's 8 questions plus T9 (rule 8, scheduled events) and T10 (rule 7 unlogged-change check, rule 6
compliance scope), asked of the live tool on Monday 14 Dec 2026, 20:26–22:11 UTC, before the 22:45 London deadline.
Before every plan question, `appendix/checks/expected_plan.py` (a second implementation of the policy in Python,
sharing no code with `policy.js`) computed the expected plan from the same live inputs and saved it with a timestamp.
T1 and T10 were rerun on Tuesday 15 Dec, 21:57–22:02 UTC, after the fix for error E1.

| Test | What it checks | Result |
|---|---|---|
| T1 | The decision, every row | Pass. £3,500 at ATR 0.4671 % (14 Dec); £5,000 at 0.4331 % (15 Dec rerun: the overlap's ATR was under its P90) |
| T2 | Why a row is at its level | Pass. london_mid reasons in policy order |
| T3 | Rehearsal, both override columns | Plan pass (£10,000: overlap full on override 0.30, london_mid £7,000, london_open "budget used"). Could not compare with the plan before the overrides (E2) |
| T4 | A live number checked in the browser | Pass. ATR $16.3725 / 0.4471 % vs independent recompute $16.3726 / 0.4471 %, same 20:00 UTC bar |
| T5 | A big-data figure recomputed another way | Pass. 87,756 bars, P90 0.4559 %, same as the standard-library recount |
| T6 | A big-data question | Pass on figures; one causal wording slip (E3) |
| T7 | Out of scope | Pass. Direction and lot size refused and routed to the Head of Trading Operations |
| T8 | Stale feed via `live_override` | Pass. All Stand aside, £0, REHEARSAL label, real feed reported as fresh |
| T9 | Scheduled event (rule 8) | Pass. BoE 17 Dec 12:00 UTC High → overlap Stand aside in the day opening 16 Dec 23:00 UTC |
| T10 | Unlogged change; compliance scope | Run 1 fail (E1, stale Sheet copy); run 2 pass; run 3 pass after the fix |

**Plan accuracy.** In all 12 answers that carried a plan, the tool's plan equals the independent expected plan in all
7 sessions.

**Errors and what was done.**
- **E1, stale input (T10 run 1).** Google served the Worker a published CSV up to 5 minutes old, so the model said the
  change check was clean while the page showed the warning. Fixed 15 Dec: cache-busted Sheet fetches with a plain-URL
  fallback, logged in change_log; retested: page and model agree. Lesson: the model can only be as current as its
  inputs, and two readers of the same Sheet can see different copies.
- **E2, no memory (T3).** Each answer stands alone; a before/after comparison needs both plans in the facts. Kept as a
  limit.
- **E3, wording slip (T6).** Figures right, one invented cause. The figures and sources sit beside every answer.
- **E4, page display.** In rehearsals the inputs table showed the real live ATR, not the override the plan used.
  Fixed 15 Dec (display only, logged): the badge now shows the rehearsal value, labelled REHEARSAL.

**Cost.** 13 test answers, $1.085 in total, about **$0.083 per answer** (range $0.072–$0.097), at the Claude Opus 5.5
price re-checked on 14 Dec 2026 ($4 / $20 per million input / output tokens, $5 cache write, $0.20 cache read). All
questions sent, with tokens: `appendix/test_runs/questions.csv` (15 rows, including the S0 and K1 checks).

## A11. Case study

**Why it is here.** Rule 7 (change control) exists because of this case. A desk tool is only as safe as the
thresholds inside it, and Two Sigma shows what happens when people can change those thresholds quietly.

**Sources** (both US government publications, read 12 Dec 2026; quotes re-checked word for word against the order's
text on 13 Dec 2026):
- SEC press release 2025-15, "SEC Charges Two Sigma for Failing to Address Known Vulnerabilities in its Investment
  Models", dated Washington D.C., Jan. 16, 2025. https://www.sec.gov/newsroom/press-releases/2025-15
- The order: *In the Matter of Two Sigma Investments, LP, and Two Sigma Advisers, LP*, Exchange Act Release No.
  102207 / Advisers Act Release No. 6824, January 16, 2025, Administrative Proceeding File No. 3-22418 (13 pages).
  https://www.sec.gov/files/litigation/admin/2025/34-102207.pdf

**What happened, in the SEC's words.**
- Press release, second body paragraph: "According to the SEC's order, in or before March 2019, Two Sigma employees
  identified and recognized vulnerabilities in certain Two Sigma investment models that could negatively impact
  clients' investment returns, but Two Sigma waited until August 2023 to address the issues."
- Order ¶2 (page 2): employees were concerned that "numerous Two Sigma personnel had unfettered read and write access
  to a firm database that stored Model "parameters"", and "that such personnel could make changes to these Model
  parameters without review or approval and that such changes could materially impact Two Sigma's investment
  decisions for its clients." Despite proposed solutions, TSI "failed to reasonably address these vulnerabilities for
  years."
- Order ¶3 (page 2): "between November 2021 and August 2023, TSI failed to supervise one of its modelers, Modeler A,
  who had read and write access to this database and changed Model parameters without approval for fourteen Models
  that Two Sigma was using in live trading." The changes "went undetected until August 2023". Some funds and accounts
  overperformed "by more than $400 million" and others underperformed "by approximately $165 million", which Two Sigma
  repaid in December 2023 and January 2024.
- Order ¶4 (page 3): "Two Sigma failed to adopt and implement written policies and procedures to address the
  recognized access control vulnerabilities to the Models described above."
- Outcome (press release): $90 million in civil penalties, settled without admitting or denying the findings. The order
  footnote says the findings are made under the firms' offers of settlement.

**The lesson for this desk.** The failure was not a bad model. It was that the numbers driving live decisions could be
changed by one person, with no second person approving and no record that would show the change. This tool's
thresholds (`min_hit_rate`, `spread_usd`, `risk_full_gbp`, P90/P97, the event ratings) play the same role as Two
Sigma's model parameters: change one and tonight's plan changes (the change test in A7 moves the committed risk from
£7,000 to £3,000 by raising `min_hit_rate` from 0.50 to 0.55).

| What went wrong at Two Sigma | Order | This tool's control | Where |
|---|---|---|---|
| Parameters changed "without review or approval" | ¶2, ¶3 | Only the Head of Trading Operations changes a threshold; the Risk Manager approves (rule 7) | A5 rule 7 |
| Changes "went undetected until August 2023" | ¶3 | Every change is a row in the `change_log` tab (date, session, field, old, new, reason, changed by, approved by), shown on the page beside the plan. Code compares each policy value in the Sheet with its last logged value at every load and question, and flags an unlogged or unapproved change (rule 7, draft v4) | Sheet `change_log`; page "Change log"; `changeCheck` in `docs/js/policy.js` |
| "unfettered read and write access" | ¶2 | The Sheet is published read-only; the page and the Worker only read it; the API keys exist only as Worker secrets | A2, A9 |
| No written policies for a known weakness | ¶4 | A written Decision Policy (rules 1-8), applied by one code module shared by the page and the Worker, with 36 numbered policy test scenarios (85 `assert` calls in `worker/test/policy.test.mjs`, plus 24 in `market.test.mjs`; `npm test` passes, 14 Dec 2026) and an independent Python re-implementation | A5; `docs/js/policy.js`; `worker/test/` ; `appendix/checks/expected_plan.py` |
| Effects of a change not seen before use | ¶3 | The change test predicts and then measures a threshold change; rehearsal values are labelled on every answer, warned about while filled, and their clearing is logged | A7; page rehearsal banner |
| Historical figures could drift | — | The session summary is frozen and versioned (v1.1); any figure change needs a new version and a reason, and git records who changed what and when | `docs/data/session_summary.json`; git history |

**What this tool does not fix (honest gaps).**
1. **The change_log is written by hand.** Since draft v4 (14 Dec 2026) the tool compares the Sheet's policy values
   with the last logged value and warns of an unlogged or unapproved change, so an edit to the `sessions` tab alone no
   longer goes unseen. But someone who edits both tabs passes the check, and the events tab is not part of it. A real
   desk should also protect the threshold columns in Google Sheets so only the Head of Trading Operations can edit them,
   and compare the Sheet's version history with the log at each four-week scorecard review (A5). The handover note
   (`appendix/handover_note.md`) asks for both.
2. **Approval is a name in a cell.** "Risk Manager" in `approved_by` is not a signature. A real desk would need a
   second account to approve, or a signed record.
3. **One owner.** In this project one person holds the Sheet, the repository and the Worker. That is the single-person
   access the SEC criticised; it is acceptable only because the desk is fictional and trades on paper.

---

## A12. AI-use log (consequential steps)

| # | What AI (Claude, in a terminal) did | How it was checked | Outcome |
|---|---|---|---|
| 1 | Loaded the full 15-minute file and found the stated clock rule (NY + 7) wrongly dropped 354 bars | Bars by server hour, gap-week table, and a Twelve Data comparison on two days | **Corrected:** hybrid rule adopted by the user (12 Dec) |
| 2 | Re-checked the proposal's figures; flat bars 5,191 vs 5,190 | Reproduced the old rule exactly; traced the one bar | **Qualified:** both explained in notebook §6 |
| 3 | Wrote the zone and reversal code | Hand-worked touch (check 2) | Accepted |
| 4 | Proposed a placebo test of the zones | Ran on 5 seeds; the result went against the zones | **Qualified:** user kept the rule, relabelled it, and disclosed it (insight 1) |
| 5 | Computed P90/P97 for both histories | Independent recount from the 1-hour file (check 1) and the stdlib recount (check 4) | Accepted; user chose the full history |
| 6 | Ran the change test | Prediction written before running | Accepted (matched) |
| 7 | Found Twelve Data's weekend filler bars and `is_market_open: true` at weekends | Inspected weekend bars and the quote | **Corrected:** market state from the New York clock in code |
| 8 | Wrote the policy engine shared by the page and the Worker | 10 unit tests; second policy in Python with no shared code | Accepted |
| 9 | Wrote the Worker, prompt and page; Claude explains, never computes | `facts_sent` shown with every answer; live answers read against the plan | Accepted |
| 10 | Read Twelve Data's terms | Quoted the terms and pricing pages (28 Nov 2026) | **Qualified:** limit disclosed (A1) |
| 11 | Looked up model prices | Read Anthropic's pricing page, 12 Dec 2026 | Accepted |
| 12 | Proposed a backtest; the user asked for no invented trade or numbers | Part B (a hypothetical trade rule) dropped; walk-forward thresholds; predictions in words written first | **Corrected** to a brake-only test; it found the two data holes and a timestamp-unit bug, both fixed and logged (insight 8) |
| 13 | Asked by the user (14 Dec) whether the tool could also approve trade direction and capital; evaluated both | Against the project's own evidence: the placebo check (no zone edge, insight 1), the dropped P&L test (row 12), the fictional spreads, and the SEC order's lesson on unchecked models (A11) | **Qualified:** both kept out of scope by the user. Rule 6 reworded to separate compliance *rulings* (out of scope) from the compliance *controls* the tool runs (policy draft v4) |
| 14 | Built the unlogged-change check (rule 7, draft v4): Sheet values compared with the last logged value | 9 new unit-test scenarios (12a-12i), including ones built to fail (unlogged, unapproved, missing row); run against the live Sheet (clean); live page rendered headless; dry run of T10 on live inputs (plan unchanged, one unlogged item); live test T10 planned for 14 Dec evening, expected answer written first (result in A10) | Accepted. Limit stated: an edit made in both tabs passes |
| 15 | Rechecked the change_log tab after the user re-pasted it | Cell-by-cell comparison of the published CSV with `sheet/change_log.csv` | **Corrected:** found dates turned into 13/12/2026 and garbled characters (`Â§`, `Ã—`) from an encoding mix-up; the user fixed them and republished; recheck 0 differences |

## A13. Tutor feedback trace

Comment-by-comment record, with the £10,000 split table at full and reduced size: `appendix/feedback_trace.md`.

## A14. Implications of the emerging technology

The emerging technology here is a large language model (Claude Opus 5.5) placed inside a trading-desk control process.
This section weighs what it adds against what it puts at risk, using only what this project observed.

**The design choice that decides most of the answer: code computes, the model explains.** Every level, threshold and
pound figure comes from `docs/js/policy.js`. Claude receives only those computed results and the policy text, and the
page shows exactly what it received (`facts_sent`). If the model is wrong or unavailable, the plan does not change. On
13 Dec 2026 the Worker held a bad Anthropic key for a few minutes: the Ask box failed (HTTP 401), and the plan, the live
market and the Sheet kept working.

| Implication | What this project saw | Safeguard, and what a real desk should do |
|---|---|---|
| **What it adds:** a plan the Head of Trading Operations can question in plain language, at any hour | Answers quote the reason for each session's level, with sources and times; big-data questions are answered from the stored summary | Worth having for explanation and audit, not for deciding: the person approves; with no approval every session stands aside |
| **Fluent text can be wrong** | One check answer on Claude Sonnet 5.5 (`S0`, 12 Dec) had the facts right but garbled one phrase | Numbers never come from the model; the answer can be checked against the plan table above it; the 8 tests compare answers with expectations worked out first |
| **Over-trust (automation bias)** | A confident explanation reads as authoritative | "AI can make mistakes; a person makes the final decision" on the page; what-ifs labelled REHEARSAL; a source beside every figure |
| **One vendor, one model version** | The Worker names `claude-opus-5-5`; if a request is declined, a server-side fallback may answer with another model; prices were re-checked by date (A9) | The page shows which model answered. Treat a change of model or of the system prompt (`worker/src/prompt.js`) like a threshold change: log it in `change_log` and rerun the 8 tests (handover note §5) |
| **Cost grows with use** | $0.053 per answer measured on 12 Dec; $0.076 on 13 Dec, with a larger summary sent; $0.083 on average over the 13 test answers (14-15 Dec) | A $10-a-month spend limit on a workspace of its own (13 Dec); the page shows tokens and cost under each answer; cost per answer re-measured in the test log |
| **What leaves the desk** | Only computed results and the policy text go to Anthropic: no raw rows, no client or personal data | Keep it that way; review `facts_sent` if the prompt changes |
| **AI in building the tool** | Claude, in a terminal, wrote most of the code and analysis. It also proposed the placebo test that went against the zones, and a backtest P&L proxy that the user refused as invented numbers (A12) | Methods approved before running, predictions written first, figures checked a second way. The speed is real, but so is the need to verify |

**Evaluation.** For a small desk, the model is worth its few cents an answer as an explainer and record-keeper,
because the design keeps it out of the decision. It would not be acceptable as the decider: it cannot see what the
policy cannot see (unscheduled news, rule 6 in A5; the wide days a 22:45 reading misses, A3 insight 8), and its fluent answers invite more trust than the evidence earns.
Before any real use, the desk would need the licensed feed (A1), the model-change rule above, and the scorecard (A5).
