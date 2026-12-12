# GoldSignal Session Desk

Decision-support page for the Head of Trading Operations of a fictional small UK proprietary trading desk (XAU/USD, paper trading only). By 22:45 London each evening it proposes, for each of 7 UTC sessions of the trading day opening at 23:00 UTC, **Trade full / Trade reduced / Stand aside** and a split of a £10,000 daily risk budget. A person makes the final decision.

**AI can make mistakes; a person makes the final decision.**

| Part | Where | What it does |
|---|---|---|
| Page | `docs/` (GitHub Pages) | Reads the Sheet CSV, `docs/data/session_summary.json` and the Worker at every question; shows source and time beside every figure |
| Worker | `worker/` (Cloudflare) | Twelve Data XAU/USD 1h bars + quote → live ATR(H1) % (60 s cache); sends computed results + policy text to Claude Sonnet 5.5 |
| Notebook | `notebook/analysis.ipynb` | Big-data analysis of 489,044 clean 15-minute bars (2004–2026); writes the frozen session summary |
| Sheet | `sheet/*.csv` | Templates for the Google Sheet tabs `sessions` and `change_log` |
| Appendix | `appendix/` | Insight register and other evidence |

## Keys

No key is stored in this repository or in the page. The Twelve Data and Anthropic keys are Cloudflare Worker secrets:

```powershell
cd worker
npx wrangler secret put TWELVEDATA_API_KEY
npx wrangler secret put ANTHROPIC_API_KEY
```

Local development keys go in `worker/.dev.vars` (git-ignored).

## Rerun the analysis

```powershell
.\.venv\Scripts\python.exe notebook\tools\build_analysis_nb.py notebook\analysis.ipynb
cd notebook; ..\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace analysis.ipynb
```

The raw Kaggle files (`data/raw/`) are not committed. Source: *XAU/USD Gold Price Historical Data (2004–2026)*, novandraanugrah, Kaggle, CC0.

## Tests

```powershell
cd worker; npm test
```
