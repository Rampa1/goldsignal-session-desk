# Handover note: GoldSignal Session Desk

For a colleague taking over the tool. Page: https://rampa1.github.io/goldsignal-session-desk/ · code and notebook:
https://github.com/Rampa1/goldsignal-session-desk. The desk is fictional and trades gold on paper; the tool proposes,
and the Head of Trading Operations decides by 22:45 London. Day-to-day detail (events tab, banners, scorecard):
`appendix/operations_guide.md`.

**1. Rerun the analysis on a new release of the data.** Download `archive.zip` from the Kaggle page
(novandraanugrah, *XAU/USD Gold Price Historical Data*) into `data\raw\` and extract it there. Set up Python 3.13
from `notebook\requirements.txt`, then run the notebook end to end (about one minute); exact commands are in
`README.md`. Before running, move the "last 3 years" window (`L3_START`, `L3_END` in
`notebook\tools\build_analysis_nb.py`) to the new file's last three years, and write down what you expect to change.

**2. Refresh the stored summary.** The notebook writes `docs\data\session_summary.json` and a CSV copy. Raise
`summary_version` and record the reason; any changed figure is a threshold change (step 5). Commit and push: GitHub
Pages serves the new summary within about 10 minutes.

**3. Check after a refresh** (all must pass before the page is used):
- The cleaning log reconciles: rows in, flat bars dropped, rows out; every bar falls in exactly one session.
- The clock check still holds: cleaning step 3a (bars in New York closed hours) drops 0 bars, as now.
- `py appendix\checks\independent_recount.py` agrees with the notebook, and §11 check 1 (ATR percentiles from the 1h
  file) agrees as closely as now (within 0.0013 percentage points).
- `npm test` passes in `worker\`, and `appendix\checks\expected_plan.py` gives the same plan as the page.
- The page shows the new `summary_version`, and every session's P90/P97 and reversal rate are the new figures.

**4. Keep the tool running.** `/health` on https://goldsignal-session-desk.jeynah.workers.dev should answer ok. The
Sheet tabs (`sessions`, `events`, `change_log`) must stay published as CSV with the same column names; a republished
link must be updated in `docs\js\config.js` and `worker\wrangler.toml`, then `npx wrangler deploy`. Keep the events tab
four weeks ahead from official calendars. Twelve Data's free plan allows internal use only: a real desk needs a
business plan.

**5. Change control.** Every change to a threshold, an event rating, the model or the prompt is a row in `change_log`
with the Risk Manager's approval. After a model or prompt change, rerun the test questions in `appendix\test_log.md`.

**6. Replace a key.** Keys live only as Cloudflare Worker secrets. In an ordinary PowerShell window, from `worker\`:
`npx wrangler secret put ANTHROPIC_API_KEY` (create the new key in the Console workspace `goldsignal-session-desk`,
which has a $10 monthly spend limit; auto-reload is off, so top up the prepaid credit by hand) or `npx wrangler secret put TWELVEDATA_API_KEY`. Then revoke the old key and ask
one question to confirm. Never put a key in the repository, the Sheet or the page.

**7. Stop and escalate to the Risk Manager when:**
- any check in step 3 fails, or the clock or column format of the data has changed;
- a refresh changes which sessions qualify, or moves the committed risk on a calm day;
- the page shows "Unlogged change" and nobody can explain it;
- the feed is stale or the Worker fails for a whole evening (every session is then Stand aside: do not trade around it);
- the four-week scorecard fails twice in a row (refuse the plan until reviewed);
- the Anthropic spend limit is reached or a key may have leaked (replace it at once).
