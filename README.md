# GoldSignal Session Desk

Decision-support page for the Head of Trading Operations of a fictional small UK proprietary trading desk (XAU/USD, paper trading only). By 22:45 London each evening it proposes, for each of 7 UTC sessions of the trading day opening at 23:00 UTC, **Trade full / Trade reduced / Stand aside** and a split of a £10,000 daily risk budget. A person makes the final decision.

**AI can make mistakes; a person makes the final decision.**

| Part | Where | What it does |
|---|---|---|
| Page | `docs/` (GitHub Pages) | Reads the Sheet CSV, `docs/data/session_summary.json` and the Worker at every question; shows source and time beside every figure |
| Worker | `worker/` (Cloudflare) | Twelve Data XAU/USD 1h bars + quote → live ATR(H1) % (60 s cache); sends computed results + policy text to Claude Opus 5.5 |
| Notebook | `notebook/analysis.ipynb` | Big-data analysis of 489,044 clean 15-minute bars (2004–2026); writes the frozen session summary |
| Sheet | `sheet/*.csv` | Templates for the Google Sheet tabs `sessions`, `events` and `change_log`; the set-up values the unlogged-change check starts from are in `docs/js/sheet_baseline.js` |
| Appendix | `appendix/` | Insight register and other evidence |

## Keys

No key is stored in this repository or in the page. The Twelve Data and Anthropic keys are Cloudflare Worker secrets:

```powershell
cd worker
npx wrangler secret put TWELVEDATA_API_KEY
npx wrangler secret put ANTHROPIC_API_KEY
```

Run these in an ordinary PowerShell window: wrangler must be able to prompt for the value (through a non-interactive
shell it stores a bad value). Local development keys go in `worker/.dev.vars` (git-ignored).

## Rerun the analysis

The raw Kaggle files (`data/raw/`) are not committed: the 1-minute file alone is 348 MB. Source: *XAU/USD Gold Price
Historical Data (2004–2026)*, novandraanugrah, Kaggle, CC0.

**1. Get the data.** Download `archive.zip` from
https://www.kaggle.com/datasets/novandraanugrah/xauusd-gold-price-historical-data-2004-2024 (this project used the copy
downloaded on 6 Dec 2026: 103,449,070 bytes, 9 semicolon-separated CSV files). Save it as `data\raw\archive.zip`, then
extract it into the same folder. The notebook reads `archive.zip`, `XAU_15m_data.csv` and `XAU_1h_data.csv` (the last
one for the independent check in §11). The event-date table `data/events/release_dates.csv` is committed, so §14 needs
no download.

```powershell
Expand-Archive data\raw\archive.zip -DestinationPath data\raw
```

**2. Set up Python** (built with Python 3.13, from the repository root):

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r notebook\requirements.txt
```

**3. Run the notebook end to end** (about one minute). The first command regenerates the notebook from its generator;
skip it to run the saved notebook as it is.

```powershell
.\.venv\Scripts\python.exe notebook\tools\build_analysis_nb.py notebook\analysis.ipynb
cd notebook; ..\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace analysis.ipynb
```

**4. Check the result.** The cleaning log should show 494,235 rows in and **489,044** clean 15-minute bars out. The
figures in `docs/data/session_summary.json` should be unchanged; only `built_utc` changes on every run. For a second
route that uses the standard library only: `py appendix\checks\independent_recount.py`, whose output should match
`appendix\checks\independent_recount_output.txt`.

## Tests

```powershell
cd worker; npm test
```
