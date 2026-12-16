# Desk operations guide: GoldSignal Session Desk (detail behind the one-page handover note)

For the Head of Trading Operations who runs the desk tool, and the Risk Manager who approves changes. The desk is
fictional and trades gold (XAU/USD) on paper only. The tool recommends; **a person makes the final decision**.

Page: https://rampa1.github.io/goldsignal-session-desk/

## 1. Every evening, by 22:45 London

1. Open the page. Read the banners at the top first:
   - **Market closed** (weekend): every session is Stand aside. Nothing to approve.
   - **Stale** (the newest closed hourly bar is more than 120 open-market minutes old) or **live not read** (the Worker
     did not answer): every session is Stand aside. Do not trade around it; refresh after a few minutes.
   - **Rehearsal values filled**: this is not the real decision. Clear the `live_override` and
     `risk_budget_override` cells in the `sessions` tab, log the clearing in `change_log` (section 3), and refresh.
   - **Events tab not read** or **unreadable rows**: fix the tab (section 2). While the tab cannot be read, every
     session is Stand aside (rule 8 fails safe).
   - **Change control: unlogged change** or **logged without approval**: a policy value in the `sessions` tab differs
     from its last row in `change_log`, or that row has no `approved_by`. Find out who changed it and why, log it with
     the Risk Manager's approval (section 3) or put the value back, and refresh before deciding. The plan below the
     banner uses the Sheet as it stands.
2. Read **Tonight's plan**: a level (Trade full / Trade reduced / Stand aside) and a risk figure for each of the 7
   sessions, with the reasons, and the budget bar (at most £10,000).
3. Optional: ask a question in the **Ask** box. Claude explains the computed plan; it does not change it, and it will
   say when a question is outside the tool (entries, direction, unscheduled news, capital, and compliance rulings,
   which go to the compliance function).
4. **Approve or refuse the plan by 22:45 London.** The tool has no approve button. Write the decision, its time and
   your name in the desk's own decision log; the pilot scorecard (measure M4, "decided by 22:45") needs that record.
   With no approval, every session is Stand aside.
5. Before a later session you may re-check the page. A re-check can **lower** a level, never raise it.

## 2. Weekly: keep the events tab up to date

The `events` tab drives rule 8: an event inside a session's window makes that session Stand aside (High) or at most
Trade reduced (Medium); Low is shown only.

- **Who:** the Head of Trading Operations enters rows and puts their role in `entered_by`. A new impact rating, or
  a changed one, is a threshold change: log it in `change_log` with the Risk Manager's approval (section 3).
- **When:** every Monday, check that the next four weeks are entered. Add a row as soon as an official calendar
  announces a date.
- **From which calendars** (official sources only; never a news site or a guess):
  - FOMC rate decisions: https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (statement time from the
    Fed's own announcement)
  - US jobs report (Employment Situation): https://www.bls.gov/schedule/news_release/empsit.htm (bls.gov blocks
    scripts; open it in a browser)
  - Bank of England Bank Rate: https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates
- **Ratings in use** (event test, notebook §14 and insight 9): FOMC = High; US jobs report = Medium. ECB and US CPI
  were tested and rated Low, so entering them is optional (shown only). **The BoE rating High is a desk judgement,
  not tested**; review it once enough BoE days are in the data.
- **Format:** columns `event_date_utc, event_time_utc, event, country, impact, source, entered_by`. Dates as
  YYYY-MM-DD, times as HH:MM **in UTC**, impact exactly `High`, `Medium` or `Low`, and the calendar's link in
  `source`. Mind US summer time: the jobs report is 13:30 UTC in winter and 12:30 UTC in US summer time.
- **What the template holds** (`sheet/events.csv`, 13 Dec 2026): BoE 17 Dec 2026; all eight 2027 FOMC decisions;
  all eight 2027 BoE decisions; all 12 US jobs reports of 2027. FOMC dates are tentative until the previous meeting
  confirms them: re-check the Fed page after each meeting. **Still to add:** 2028 dates, once published.
- **Do not re-import the tab with "Replace current sheet".** On 13 Dec 2026 that broke the published link (Google
  answered "Page not found"), and the tab had to be republished under a new link, which then had to be changed in
  `docs/js/config.js` and `worker/wrangler.toml` and the Worker redeployed. Type or paste rows into the existing tab
  instead. A newly published link can also fail for a minute or two before it settles.
- After an edit, Google can serve the old published copy for a few minutes. If the page still shows old rows, wait
  and refresh.

## 3. Any change to a threshold: change_log first (rule 7)

This is the Two Sigma lesson (appendix A11): numbers that drive live decisions must not change without a second
person approving and a record that shows the change.

- Only the Head of Trading Operations changes a threshold (`min_hit_rate`, `spread_usd`, `risk_full_gbp`, `enabled`,
  an event rating), and only after the Risk Manager approves.
- Add one row to the `change_log` tab **for every change**: `change_date, session_id, field, old_value, new_value,
  reason, changed_by, approved_by`. Write `field` exactly as the column name (e.g. `min_hit_rate`), and `session_id` as
  one session, `all`, or a list such as `london_open; london_mid`: the page checks the Sheet against these rows. The
  page shows the last 10 rows.
- Rehearsal values (`live_override`, `risk_budget_override`) are for practice only. Clear them after use and log
  the clearing.
- The page **checks** every policy value in the `sessions` tab (`start_utc`, `end_utc`, `risk_full_gbp`,
  `min_hit_rate`, `spread_usd`, `enabled`) against its last logged value and shows "Unlogged change" if they differ
  (rule 7). It cannot catch an edit made in both tabs, and it does not cover the events tab. So also protect the
  threshold columns in Google Sheets so only the Head of Trading Operations can edit them, and compare the Sheet's
  version history with `change_log` at each scorecard review.
- The historical figures (`docs/data/session_summary.json`, version 1.1, frozen) change only with a new version
  number and a written reason, through the notebook.

## 4. Every four weeks: the pilot scorecard

Score the brake on the last four weeks (appendix A5): pass/fail on M1 (cut sessions' median range above usual; needs
five or more cut session-days), M4 (decided by 22:45), M5 (no rehearsal value left), M6 (every change logged);
information only on M2 and M3. **One fail = a review. A second fail in a row = refuse the plan** until the review
is done.

## 5. Keys, accounts and costs

- The Twelve Data key and the Anthropic key live **only** as Cloudflare Worker secrets. To replace one, from
  `worker/`: `npx wrangler secret put TWELVEDATA_API_KEY` or `npx wrangler secret put ANTHROPIC_API_KEY`. Never put a
  key in the repository, the Sheet or the page.
- **Twelve Data:** free Basic plan, 8 credits a minute and 800 a day. Its terms allow personal or internal use;
  showing the data on a public page needs a business plan (appendix A1). A real desk must buy that plan or make the
  page private.
- **Anthropic:** each answer costs about 8 US cents (average of the 13 test answers, 14-15 Dec 2026; the page shows the tokens and the estimated cost under each
  answer). The Worker's key belongs to its own Console workspace, `goldsignal-session-desk`, which has a **$10 monthly
  spend limit** (set 13 Dec 2026): the Worker accepts questions only from the page's address, but that does not stop a
  script from calling it. To replace the key, create it in that workspace (Scope = the workspace) and run the
  `wrangler secret put` command in an ordinary PowerShell window, so that wrangler can prompt for it.
- **Changing the model or the system prompt** (`MODEL` in `worker/src/index.js`, or `worker/src/prompt.js`) is a
  change like a threshold change: log it in `change_log`, with the Risk Manager's approval, and rerun the 8 questions in
  `appendix/test_log.md` before relying on the new answers (appendix A14).

## 6. Where everything lives

| What | Where |
|---|---|
| Page | GitHub Pages, `docs/` in https://github.com/Rampa1/goldsignal-session-desk |
| Worker (live data, Claude) | https://goldsignal-session-desk.jeynah.workers.dev (`/health` should answer ok); code in `worker/` |
| Sheet tabs | `sessions`, `change_log`, `events`; published read-only as CSV (links in `docs/js/config.js` and `worker/wrangler.toml`) |
| Set-up values (for the change check) | `docs/js/sheet_baseline.js` (= `sheet/sessions.csv`); a new session row needs a code change there |
| Decision policy | appendix A5; code in `docs/js/policy.js` (shared by the page and the Worker); tests: `npm test` in `worker/` |
| Historical figures | `notebook/analysis.ipynb` → `docs/data/session_summary.json` |
| Event dates and test | `notebook/tools/build_event_dates.py`, `data/events/`; notebook §14 |
| Known limits | `appendix/insight_register.md` (limits) and the page's "Limits" list |

## 7. Known limits to keep in mind

- The reversal rate is a property of the desk's outcome rule in each session, not proof that the zones work (the
  placebo check found no zone edge; insight 1).
- The Kaggle file names no original price source, and it has no bars 13 Sep - 14 Oct 2025 and 13 - 22 Jan 2026.
- The brake cuts risk on wide days; it does not catch every wide day, and it makes no profit claim.
- Unscheduled news is outside the tool: those calls belong to the Head of Trading Operations.
