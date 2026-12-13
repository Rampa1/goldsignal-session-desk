"""Generates notebook/analysis.ipynb (Day 1 sections). Run with the project venv."""
import sys, nbformat as nbf

nb = nbf.v4.new_notebook()
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip("\n")))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip("\n")))

md(r"""
# GoldSignal Session Desk: big-data analysis

**Seat:** Head of Trading Operations, a typical small UK proprietary trading desk (fictional, paper trading only).
**Decision supported:** by 22:45 London, Trade full / Trade reduced / Stand aside for each of 7 UTC sessions of the trading day opening 23:00 UTC.

This notebook is rerunnable end to end (Kernel → Restart & Run All). It reads the full 15-minute file; nothing is sampled. Every deliberate filter is a logged preparation step with row counts and close-price totals before and after.

| Item | Value |
|---|---|
| Dataset | *XAU/USD Gold Price Historical Data (2004–2026)* |
| Publisher (uploader) | novandraanugrah, Kaggle |
| Link | https://www.kaggle.com/datasets/novandraanugrah/xauusd-gold-price-historical-data-2004-2024 |
| Licence | CC0: Public Domain |
| Original price source | Not named by the uploader at time of writing → recorded as a limit (open item) |
| File used | `XAU_15m_data.csv` from `archive.zip` (9 CSVs, semicolon-separated) |

Sections: 1 Load · 2 Server time → UTC · 3 Cleaning · 4 Sessions · 5 Metric card (ATR(H1) % of price) · 6 Re-check of the proposal figures · 7 Zone reversals and qualification · 8 ATR % thresholds (P90/P97) · 9 Session summary file · 10 Change test · 11 Checks · 12 Freeze · 13 Backtest of the volatility brake.
""")

code(r"""
import hashlib, zipfile, datetime as dt
from pathlib import Path
import numpy as np
import pandas as pd

pd.set_option("display.width", 160)
pd.set_option("display.float_format", "{:,.4f}".format)
RAW = Path("../data/raw")
ZIP = RAW / "archive.zip"
CSV = RAW / "XAU_15m_data.csv"

def sha256(p, n=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(n), b""):
            h.update(b)
    return h.hexdigest()

if not CSV.exists():                       # extract on first run
    zipfile.ZipFile(ZIP).extract(CSV.name, RAW)

print("archive.zip modified :", dt.datetime.fromtimestamp(ZIP.stat().st_mtime).isoformat(timespec="minutes"))
print("XAU_15m_data.csv size:", f"{CSV.stat().st_size:,} bytes")
print("XAU_15m_data.csv sha256:", sha256(CSV))
""")

md("## 1. Load the full 15-minute file")
code(r"""
raw = pd.read_csv(CSV, sep=";")
raw["server_time"] = pd.to_datetime(raw["Date"], format="%Y.%m.%d %H:%M")

load_log = pd.Series({
    "rows": len(raw),
    "columns (as delivered)": raw.shape[1] - 1,
    "column names": ", ".join(raw.columns[:-1]),
    "first bar (server time)": raw["server_time"].min(),
    "last bar (server time)": raw["server_time"].max(),
    "duplicate timestamps": int(raw["server_time"].duplicated().sum()),
    "null cells": int(raw.isna().sum().sum()),
    "sorted ascending": bool(raw["server_time"].is_monotonic_increasing),
    "bars with High < max(Open, Close)": int((raw.High < raw[["Open", "Close"]].max(axis=1)).sum()),
    "bars with Low > min(Open, Close)": int((raw.Low > raw[["Open", "Close"]].min(axis=1)).sum()),
    "sum of Close (USD)": f"{raw.Close.sum():,.2f}",
})
load_log.to_frame("value")
""")

md(r"""
## 2. Server time → UTC

The file's timestamps are in the data vendor's **server clock**, not UTC. The proposal's rule was *server = New York + 7 h* (UTC+2 in winter, UTC+3 in summer, switching on **US** dates), based on server hour 00 holding only 354 bars, read as the New York 17:00 daily break.

That rule cannot be tested on ordinary weeks, because *NY+7* and *UTC+2/+3 on EU dates* give identical times there. The two rules only disagree in the **gap weeks**: 2–3 weeks each March and about one week each October/November, when the US has changed its clocks and the EU has not. The evidence below looks at those weeks.
""")
code(r"""
server_hour = raw["server_time"].dt.hour
print("Bars by server hour:")
print(server_hour.value_counts().sort_index().to_frame("bars").T.to_string())

# Gap days: calendar days when US and EU daylight-saving status differ (checked at 12:00 UTC)
noon = pd.date_range("2004-01-01 12:00", "2026-12-31 12:00", freq="D", tz="UTC")
us_dst = (noon.tz_convert("America/New_York").tz_localize(None) - noon.tz_localize(None)) == pd.Timedelta(hours=-4)
eu_dst = (noon.tz_convert("Europe/Athens").tz_localize(None) - noon.tz_localize(None)) == pd.Timedelta(hours=3)
gap_days = set(noon[us_dst != eu_dst].date)
raw["gap_week"] = raw["server_time"].dt.date.isin(gap_days)

h00 = raw[server_hour == 0]
print(f"\nServer-hour-00 bars: {len(h00)}; inside gap weeks: {h00.gap_week.sum()}; "
      f"first {h00.server_time.min()}, last {h00.server_time.max()}")
""")
code(r"""
g = raw[raw.gap_week]
evidence = (g.assign(year=g.server_time.dt.year, h=g.server_time.dt.hour)
              .groupby("year")
              .agg(trading_days=("server_time", lambda s: s.dt.date.nunique()),
                   bars_h22=("h", lambda s: (s == 22).sum()),
                   bars_h23=("h", lambda s: (s == 23).sum()),
                   bars_h00=("h", lambda s: (s == 0).sum())))
evidence
""")
md(r"""
**Reading the gap-week table.** The market breaks at 17:00–18:00 New York every day.

* Under *NY+7*, the break is server hour **00** all year round, and server hour 23 (New York 16:00) trades.
* Under *UTC+2/+3 on EU dates*, in gap weeks the server is NY+6: the break moves to server hour **23**, and server hour 00 is the New York 18:00 reopen.

| Years | h23 in gap weeks | h00 in gap weeks | Fits |
|---|---|---|---|
| 2005–2014 | traded | empty | **NY+7** |
| 2015–2019, spring 2020 | empty | empty | cannot tell (both hours missing) |
| Oct 2020–2025 | empty | **traded, 4 bars a day** | **EU rule** |

So the 354 server-hour-00 bars are not break bars. They are the **18:00 New York reopen hour** in post-2020 gap weeks, and the NY+7 rule would wrongly drop them as "closed hours".

**Independent check against Twelve Data.** On 12 Dec 2026 I pulled XAU/USD 1-hour bars from Twelve Data for a normal winter day (11 Feb 2025) and a gap day (18 Mar 2025: US already on summer time, EU not). On both days Twelve Data's missing hour (the New York break) moves by one hour in Twelve Data's own clock: 09:00 on 11 Feb, 08:00 on 18 Mar. So Twelve Data's clock is not tied to US daylight saving. The cell below matches the file's hourly closes (the close of each server hh:45 bar) to Twelve Data's closes.
""")
code(r"""
# Twelve Data XAU/USD 1h closes, retrieved 2026-12-12 via the Twelve Data connector (timestamps in Twelve Data's clock)
td = {
    "11 Feb 2025 (normal week)": {"2025-02-11 01:00": 2908.68994, "2025-02-11 05:00": 2905.19995, "2025-02-11 12:00": 2934.10010,
                                  "2025-02-11 13:00": 2919.21997, "2025-02-11 19:00": 2907.46997, "2025-02-11 23:00": 2889.53003},
    "18 Mar 2025 (gap week)":    {"2025-03-18 01:00": 2998.63989, "2025-03-18 05:00": 2999.42993, "2025-03-18 12:00": 3005.81006,
                                  "2025-03-18 13:00": 3010.95996, "2025-03-18 19:00": 3026.57007, "2025-03-18 23:00": 3034.29004},
}
close_at = raw.set_index("server_time")["Close"]
rows = []
for day, pts in td.items():
    for off in range(-14, 15):
        # file hourly close = close of the server (hh+off):45 bar
        d = [abs(close_at.get(pd.Timestamp(t) + pd.Timedelta(hours=off, minutes=45), np.nan) - c) for t, c in pts.items()]
        if not np.isnan(d).any() and max(d) < 1.0:
            rows.append({"day": day, "server = Twelve Data clock +": f"{off:+d} h", "max |close diff| USD": round(max(d), 2)})
pd.DataFrame(rows)
""")
md(r"""
The file sits at the **same offset** from Twelve Data on both days, but Twelve Data's offset from New York changed by one hour between them. So on 18 Mar 2025 the file's server clock was **NY+6 (UTC+2)**, not NY+7. That confirms the EU rule for the recent period. (Twelve Data's hourly history does not reach back before 2020, so the pre-2015 NY+7 behaviour rests on the gap-week table alone.)

**Conversion used (decided with the Head of Trading Operations, 12 Dec 2026): hybrid.**
* Server time before **2020-10-25** (a Sunday, market closed): New York local = server − 7 h, then localise to America/New_York and convert to UTC.
* From 2020-10-25: server time is UTC+2 with EU summer time (UTC+3). It is localised as `Europe/Athens`, which follows exactly those rules, and converted to UTC.

The cut-off is the earliest point the data proves the EU rule. For 2015–2019 the two rules differ only for gap-week bars, and no bar falls in the break either way.
""")
code(r"""
CUTOFF = pd.Timestamp("2020-10-25")
st = raw["server_time"]
utc_ny7 = (st - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="raise", nonexistent="raise").dt.tz_convert("UTC")
utc_eu  = st.dt.tz_localize("Europe/Athens", ambiguous="raise", nonexistent="raise").dt.tz_convert("UTC")
raw["utc"] = utc_ny7.where(st < CUTOFF, utc_eu)
raw["ny"] = raw["utc"].dt.tz_convert("America/New_York")

moved = (raw["utc"] != utc_ny7)
print("UTC unique:", raw.utc.is_unique, "| UTC sorted:", raw.utc.is_monotonic_increasing)
print(f"Bars whose UTC time differs from the NY+7 rule: {moved.sum():,} "
      f"(all in gap weeks: {bool(raw.loc[moved, 'gap_week'].all())}, all on/after cut-off: {bool((st[moved] >= CUTOFF).all())})")
print("UTC range:", raw.utc.min(), "→", raw.utc.max())
print("\nBars by New York hour (17 should be empty after conversion, apart from genuine anomalies):")
print(raw["ny"].dt.hour.value_counts().sort_index().to_frame("bars").T.to_string())
""")

md(r"""
## 3. Cleaning (preparation steps)

| Step | Rule | Why |
|---|---|---|
| 3a | Drop bars whose **New York** open time falls in closed hours: 17:00–18:00 daily, Friday from 17:00, all Saturday, Sunday before 18:00 | Outside the traded market; any such bar is a feed artefact |
| 3b | Drop **flat bars** (Open = High = Low = Close) | No price movement: a stale tick or vendor fill, not trading |

The order matters: 3b counts flat bars **after** 3a. Step 3a stays in the pipeline as a guard, even though it removes nothing here (see below), so that a new data release with stray break-hour bars gets cleaned and logged.
""")
code(r"""
def step(name, before, after):
    return {"step": name,
            "rows before": len(before), "rows removed": len(before) - len(after), "rows after": len(after),
            "sum Close before (USD)": round(before.Close.sum(), 2), "sum Close removed (USD)": round(before.Close.sum() - after.Close.sum(), 2),
            "sum Close after (USD)": round(after.Close.sum(), 2)}

h, dow = raw["ny"].dt.hour, raw["ny"].dt.day_of_week          # Mon=0 … Sun=6
closed = (h == 17) | ((dow == 4) & (h >= 17)) | (dow == 5) | ((dow == 6) & (h < 18))
s3a = raw[~closed].copy()
flat = (s3a.Open == s3a.High) & (s3a.High == s3a.Low) & (s3a.Low == s3a.Close)
clean = s3a[~flat].copy().reset_index(drop=True)

prep_log = pd.DataFrame([step("3a closed hours (NY time)", raw, s3a), step("3b flat bars", s3a, clean)])
prep_log.style.format({c: "{:,.2f}" for c in prep_log.columns if c.startswith("sum")} | {c: "{:,}" for c in prep_log.columns if c.startswith("rows")})
""")
code(r"""
if closed.any():
    print("Closed-hour bars removed, by New York weekday × hour:")
    display(pd.crosstab(raw.loc[closed, "ny"].dt.day_name(), raw.loc[closed, "ny"].dt.hour))
else:
    print("Step 3a removed no bars: after the hybrid conversion no bar opens inside New York closed hours.")
print("Flat bars removed by year:")
display(s3a.loc[flat, "server_time"].dt.year.value_counts().sort_index().to_frame("bars").T)
""")

md(r"""
## 4. Assign every bar to exactly one session

A bar belongs to the session that contains its **UTC open time**. Start is inclusive, end exclusive. All boundaries fall on the hour, so the UTC hour alone decides.

| session_id | UTC window | UTC open hours |
|---|---|---|
| asia_early | 23:00–01:00 | 23, 00 |
| tokyo | 01:00–07:00 | 01–06 |
| london_open | 07:00–09:00 | 07–08 |
| london_mid | 09:00–12:00 | 09–11 |
| ldn_ny_overlap | 12:00–16:00 | 12–15 |
| ny_pm | 16:00–21:00 | 16–20 |
| ny_late | 21:00–23:00 | 21–22 |

asia_early opens at 23:00 UTC on the **previous** calendar day. The `trading_day` column labels each bar with the UTC date of the 23:00 open it belongs to.
""")
code(r"""
SESSIONS = pd.DataFrame([
    ("asia_early",     "Asia early",           23,  1),
    ("tokyo",          "Tokyo",                 1,  7),
    ("london_open",    "London open",           7,  9),
    ("london_mid",     "London mid-morning",    9, 12),
    ("ldn_ny_overlap", "London–New York overlap", 12, 16),
    ("ny_pm",          "New York afternoon",   16, 21),
    ("ny_late",        "New York late / break", 21, 23),
], columns=["session_id", "session_name", "start_utc", "end_utc"])

hour_to_session = {}
for r in SESSIONS.itertuples():
    hrs = range(r.start_utc, r.end_utc) if r.start_utc < r.end_utc else list(range(r.start_utc, 24)) + list(range(0, r.end_utc))
    for hh in hrs:
        assert hh not in hour_to_session, f"hour {hh} in two sessions"
        hour_to_session[hh] = r.session_id
assert sorted(hour_to_session) == list(range(24)), "every UTC hour must map to a session"

order = pd.CategoricalDtype(SESSIONS.session_id, ordered=True)
clean["session_id"] = clean["utc"].dt.hour.map(hour_to_session).astype(order)
clean["trading_day"] = (clean["utc"] + pd.Timedelta(hours=1)).dt.date    # 23:00 UTC belongs to next day's plan

# Independent membership test: count, for each bar, how many windows contain it
hr = clean["utc"].dt.hour
hits = sum(((hr >= r.start_utc) & (hr < r.end_utc)) if r.start_utc < r.end_utc else ((hr >= r.start_utc) | (hr < r.end_utc))
           for r in SESSIONS.itertuples())
print("bars in exactly one window:", int((hits == 1).sum()), "| in none:", int((hits == 0).sum()), "| in more than one:", int((hits > 1).sum()))

counts = clean["session_id"].value_counts().reindex(SESSIONS.session_id).rename("clean_15m_bars")
sess_table = SESSIONS.set_index("session_id").join(counts).astype({"start_utc": "Int64", "end_utc": "Int64", "clean_15m_bars": "Int64"})
sess_table.loc["TOTAL", "clean_15m_bars"] = counts.sum()
print("sum of session counts == clean rows:", int(counts.sum()) == len(clean))
sess_table
""")

md(r"""
## 5. Metric card: ATR(H1) as a % of price

| Field | Definition |
|---|---|
| **Name** | ATR(H1) % (hourly Average True Range as a share of price) |
| **Unit** | Percent of price (%); for example 0.25 means the typical hourly range is 0.25 % of the gold price |
| **Formula** | True range TRₜ = max(Hₜ − Lₜ, \|Hₜ − Cₜ₋₁\|, \|Lₜ − Cₜ₋₁\|) on **H1** bars. ATR uses Wilder's 14-period smoothing: ATR₁₄ = mean of the first 14 TR, then ATRₜ = (13·ATRₜ₋₁ + TRₜ) / 14. ATR% ₜ = 100 · ATRₜ / Cₜ |
| **Bar construction** | H1 bars are built from the **cleaned** 15-minute bars, grouped by UTC clock hour: Open = first, High = max, Low = min, Close = last. An hour with no clean 15-minute bars produces no H1 bar. An hour with 1–3 bars still counts, and its bar count is kept |
| **Period** | Each H1 bar is a UTC clock hour (hh:00–hh:59), labelled by its open time. History runs 2004-06-11 to 2026-01-30 (full) and Feb 2023–Jan 2026 (last 3 years) |
| **Session attribution** | An H1 bar belongs to the session containing its UTC open hour. Hour boundaries match session boundaries, so no hour is split |
| **Inclusions** | All clean trading hours, including the weekend and daily-break gaps in the true range (Cₜ₋₁ may be Friday's close for Sunday's first bar). This matches how a live feed computes ATR |
| **Exclusions** | Bars removed in step 3 (closed hours, flat bars). The first 13 H1 bars (no ATR yet) |
| **Why % of price** | Gold went from about \$384 to about \$4,900 over the file. A \$ range compares 2004 with 2025 at face value and would make every recent session look "more volatile" (the dollar-range trap, insight register) |
| **Live counterpart** | The same formula on Twelve Data XAU/USD 1h bars (the Worker computes it in code from the newest closed bars) |
| **Used for** | Policy rule 2 (session P90 / P97 thresholds over both histories) and rule 3 (the live level check) |
| **Owner / disputes** | The Head of Trading Operations owns the definition. A dispute about the number is settled by the Risk Manager, who recomputes it from this notebook. Any change goes through the `change_log` (rule 7) |
""")
code(r"""
h1 = (clean.set_index("utc")
          .groupby(pd.Grouper(freq="1h"))
          .agg(Open=("Open", "first"), High=("High", "max"), Low=("Low", "min"), Close=("Close", "last"), n15=("Close", "size"))
          .query("n15 > 0"))

prev_close = h1["Close"].shift(1)
tr = pd.concat([h1.High - h1.Low, (h1.High - prev_close).abs(), (h1.Low - prev_close).abs()], axis=1).max(axis=1)
tr.iloc[0] = h1.High.iloc[0] - h1.Low.iloc[0]

def wilder_atr(tr, n=14):
    a = tr.to_numpy(); out = np.full(len(a), np.nan)
    out[n - 1] = a[:n].mean()
    for i in range(n, len(a)):
        out[i] = (out[i - 1] * (n - 1) + a[i]) / n
    return pd.Series(out, index=tr.index)

h1["TR"] = tr
h1["ATR14"] = wilder_atr(tr)
h1["ATR_pct"] = 100 * h1["ATR14"] / h1["Close"]
h1["session_id"] = h1.index.hour.map(hour_to_session).astype(order)

print(f"H1 bars: {len(h1):,} (from {int(h1.n15.sum()):,} clean 15-min bars; sum n15 == clean rows: {int(h1.n15.sum()) == len(clean)})")
print("H1 bars by number of 15-min bars inside:", h1.n15.value_counts().sort_index().to_dict())
h1[["ATR14", "ATR_pct"]].describe().T
""")
code(r"""
# Preview only (thresholds are set in the summary section): typical ATR% and $ ATR by session, full history
prev = h1.dropna(subset=["ATR_pct"]).groupby("session_id", observed=True).agg(
    h1_bars=("ATR_pct", "size"), median_atr_pct=("ATR_pct", "median"), median_atr_usd=("ATR14", "median"))
prev.round(4)
""")

md(r"""
## 6. Re-check of the proposal figures

The proposal and CLAUDE.md figures were produced with the NY+7 rule. Below: the stated figure, a reproduction under NY+7 (to confirm the arithmetic), and the result under the hybrid rule this notebook uses.
""")
code(r"""
def pipeline(utc):
    ny = utc.dt.tz_convert("America/New_York"); hh, dd = ny.dt.hour, ny.dt.day_of_week
    c = (hh == 17) | ((dd == 4) & (hh >= 17)) | (dd == 5) | ((dd == 6) & (hh < 18))
    f = (raw.Open == raw.High) & (raw.High == raw.Low) & (raw.Low == raw.Close) & ~c
    keep = ~c & ~f
    sc = utc[keep].dt.hour.map(hour_to_session).value_counts()
    return {"raw rows": len(raw), "closed-hour bars dropped": int(c.sum()), "flat bars dropped": int(f.sum()),
            "clean rows": int(keep.sum()), **{s: int(sc.get(s, 0)) for s in SESSIONS.session_id}}

stated = {"raw rows": 494235, "closed-hour bars dropped": 354, "flat bars dropped": 5191, "clean rows": 488691,
          "asia_early": 42917, "tokyo": 128200, "london_open": 43518, "london_mid": 65146,
          "ldn_ny_overlap": 87756, "ny_pm": 101802, "ny_late": 19352}
recheck = pd.DataFrame({"stated (proposal)": stated, "reproduced, NY+7 rule": pipeline(utc_ny7), "this notebook, hybrid rule": pipeline(raw["utc"])})
recheck["hybrid − stated"] = recheck["this notebook, hybrid rule"] - recheck["stated (proposal)"]
recheck["NY+7 reproduces?"] = np.where(recheck["reproduced, NY+7 rule"] == recheck["stated (proposal)"], "yes", "NO")
assert recheck.loc["clean rows", "this notebook, hybrid rule"] == len(clean)
recheck
""")
md(r"""
**Notes on the re-check**
* **Flat bars, 5,191 vs 5,190.** The file holds 5,191 flat bars in total, but one of them is also a closed-hour bar under NY+7. Counted after step 3a, as the pipeline runs, NY+7 drops 5,190. The stated 494,235 − 354 − 5,191 = 488,690 does not equal 488,691; 494,235 − 354 − 5,190 does.
* **The 354 bars** are the New York 18:00 reopen hour in post-Oct-2020 gap weeks (section 2). The hybrid rule keeps them, and under it **no bar at all** opens in New York closed hours. That is an internal confirmation of the conversion: a wrong clock rule puts real bars into the break.
* **Session effect.** The hybrid rule moves 8,186 gap-week bars (Oct 2020 onward) one hour later in UTC. Each session gains the hour at its start and loses the hour at its end, so most net changes are close to zero. `ny_pm` gains 356 because the hour it would lose (server 23 in gap weeks) is the break and holds no bars. `ny_late` swaps 354 reopen bars in for 357 that move to `asia_early`.
* **Headline figures to update in CLAUDE.md:** clean rows **489,044** (was 488,691); closed-hour bars dropped **0** (was 354); flat bars dropped **5,191**; `ny_pm` **102,158** (was 101,802); `ny_late` **19,349** (was 19,352). The other five sessions are unchanged.
""")

md(r"""
## 7. Zone reversals and hit rate (policy rule 2)

**Definition (one sentence, per tutor feedback):** *A zone reversal is the first touch of a live H1 fractal zone from its approach side, after which price moves 1 × ATR(H1) away from the zone's near edge within the touch bar and the next 47 fifteen-minute bars, before any 15-minute close more than 0.25 × ATR(H1) beyond the zone's far edge.*

Method agreed with the Head of Trading Operations, 12 Dec 2026:

| Element | Rule |
|---|---|
| Swings | H1 swing high: High strictly above the Highs of the 3 bars before and the 3 after (3/3 fractal). Swing low: the mirror image. Ties give no swing |
| No look-ahead | A swing is confirmed at the close of the 3rd bar after it; its zone is live from that moment |
| Zone band | Resistance (from a swing high): body top max(O, C) to High. Support (from a swing low): Low to body bottom min(O, C) |
| Touch | A 15-min bar reaches the near edge while the previous 15-min close was outside on the approach side (below resistance / above support) |
| First touch only | Each zone counts once; it retires after its first touch, or expires untouched 120 H1 bars after going live |
| ATR | ATR(H1) in USD from the last H1 bar closed before the touch bar |
| Outcome | Reversal / failure / timeout over 48 clean 15-min bars (touch bar included). If reversal and failure happen in the same bar, it counts as a failure (conservative). A window cut short by the end of data is *unresolved* and excluded |
| Hit rate | reversals / resolved touches, by the session of the touch bar's UTC open |
| Histories | Full file, and last 3 years (touch time 2023-02-01 to 2026-01-31 UTC) |
""")
code(r"""
H1i = h1.index
H, L, O, Cc = (h1[c].to_numpy() for c in ["High", "Low", "Open", "Close"])
n = len(h1)

def fractal(x, sign):
    # sign=+1 swing high, -1 swing low; strict on both sides, 3 bars each
    y = sign * x
    ok = np.ones(n, bool)
    for k in (1, 2, 3):
        prev = np.r_[np.full(k, np.inf), y[:-k]]
        nxt = np.r_[y[k:], np.full(k, np.inf)]
        ok &= (y > prev) & (y > nxt)
    ok[:3] = False; ok[-3:] = False
    return ok

hi_sw, lo_sw = fractal(H, +1), fractal(L, -1)
zones = []
for kind, mask in (("resistance", hi_sw), ("support", lo_sw)):
    for i in np.flatnonzero(mask):
        if i + 4 >= n:
            continue
        live = H1i[i + 3] + pd.Timedelta(hours=1)              # close of the 3rd bar after the swing
        exp_pos = i + 4 + 120
        expire = H1i[exp_pos] if exp_pos < n else H1i[-1] + pd.Timedelta(hours=1)
        if kind == "resistance":
            near, far = max(O[i], Cc[i]), H[i]                  # near = bottom edge (body top), far = High
        else:
            near, far = min(O[i], Cc[i]), L[i]                  # near = top edge (body bottom), far = Low
        zones.append((kind, H1i[i], live, expire, near, far))
zones = pd.DataFrame(zones, columns=["kind", "swing_bar", "live", "expire", "near", "far"])
print(f"H1 swing highs: {hi_sw.sum():,} | swing lows: {lo_sw.sum():,} | zones: {len(zones):,}")
""")
code(r"""
T = clean["utc"].dt.tz_convert(None).to_numpy()          # naive UTC datetime64 for fast searches
H1n = h1.index.tz_convert(None).to_numpy()
cH, cL, cC = (clean[c].to_numpy() for c in ["High", "Low", "Close"])
prevC = np.r_[np.nan, cC[:-1]]
atr_usd = h1["ATR14"].to_numpy()
WIN = 48

def run_touches(zones):
    out = []
    for z in zones.itertuples(index=False):
        a = np.searchsorted(T, z.live.tz_convert(None).to_datetime64(), "left")
        b = np.searchsorted(T, z.expire.tz_convert(None).to_datetime64(), "left")
        if a >= b:
            continue
        if z.kind == "resistance":
            hit = (prevC[a:b] < z.near) & (cH[a:b] >= z.near)
        else:
            hit = (prevC[a:b] > z.near) & (cL[a:b] <= z.near)
        idx = np.flatnonzero(hit)
        if idx.size == 0:
            continue
        t = a + idx[0]                                               # first touch only
        hpos = np.searchsorted(H1n, T[t] - np.timedelta64(1, "h"), "right") - 1   # last H1 bar closed before touch
        if hpos < 0 or np.isnan(atr_usd[hpos]):
            continue
        atr = atr_usd[hpos]
        e = min(t + WIN, len(T))
        if z.kind == "resistance":
            rev = np.flatnonzero(cL[t:e] <= z.near - atr)
            fail = np.flatnonzero(cC[t:e] > z.far + 0.25 * atr)
        else:
            rev = np.flatnonzero(cH[t:e] >= z.near + atr)
            fail = np.flatnonzero(cC[t:e] < z.far - 0.25 * atr)
        r0 = rev[0] if rev.size else np.inf
        f0 = fail[0] if fail.size else np.inf
        if r0 < f0:
            outcome = "reversal"
        elif f0 <= r0 and f0 < np.inf:
            outcome = "failure"
        elif e - t < WIN:
            outcome = "unresolved"
        else:
            outcome = "timeout"
        out.append((z.kind, z.swing_bar, pd.Timestamp(T[t]), z.near, z.far, atr, outcome))
    t_ = pd.DataFrame(out, columns=["kind", "swing_bar", "touch_utc", "near", "far", "atr_usd", "outcome"])
    t_["touch_utc"] = t_["touch_utc"].dt.tz_localize("UTC")
    t_["session_id"] = t_["touch_utc"].dt.hour.map(hour_to_session).astype(order)
    return t_

touches = run_touches(zones)

print(f"zones touched: {len(touches):,} of {len(zones):,}")
print(touches["outcome"].value_counts().to_string())
""")
code(r"""
L3_START, L3_END = pd.Timestamp("2023-02-01", tz="UTC"), pd.Timestamp("2026-02-01", tz="UTC")

def hit_table(t):
    t = t[t.outcome != "unresolved"]
    g = t.groupby("session_id", observed=False)
    tab = pd.DataFrame({
        "touches": g.size(),
        "reversals": g.apply(lambda x: (x.outcome == "reversal").sum()),
        "failures": g.apply(lambda x: (x.outcome == "failure").sum()),
        "timeouts": g.apply(lambda x: (x.outcome == "timeout").sum()),
    })
    tab["hit_rate"] = tab.reversals / tab.touches
    return tab

hit_full = hit_table(touches)
hit_l3 = hit_table(touches[(touches.touch_utc >= L3_START) & (touches.touch_utc < L3_END)])
print("FULL HISTORY"); display(hit_full.round(3))
print("LAST 3 YEARS (Feb 2023 – Jan 2026)"); display(hit_l3.round(3))
print("Hit rate by zone kind (full history):")
display(touches[touches.outcome != "unresolved"].groupby("kind").outcome.apply(lambda s: (s == "reversal").mean()).round(3).to_frame("hit_rate"))
""")
code(r"""
# Five sample touches, so a reader can check them by hand against the 15-min file
touches.sample(5, random_state=7).sort_values("touch_utc")
""")

md(r"""
### Qualification test (rule 2)

A session qualifies only if **hit rate ≥ `min_hit_rate` (0.50)** and its **typical 15-minute range ≥ 4 × `spread_usd`**. "Typical range" is the **median of High − Low over clean 15-minute bars in the last 3 years** (decided 12 Dec 2026). A full-history median would be dragged down by 2004-era dollar ranges, when gold was about $384: the dollar-range trap. Spreads are the fictional Sheet values.
""")
code(r"""
SPREAD = pd.Series({"asia_early": 0.40, "tokyo": 0.35, "london_open": 0.30, "london_mid": 0.30,
                    "ldn_ny_overlap": 0.25, "ny_pm": 0.30, "ny_late": 0.50}, name="spread_usd")
MIN_HIT = 0.50
rng = clean.assign(rng=clean.High - clean.Low)
l3 = rng[(rng.utc >= L3_START) & (rng.utc < L3_END)]
med_l3 = l3.groupby("session_id", observed=False).rng.median().rename("median_15m_range_usd_l3")
med_full = rng.groupby("session_id", observed=False).rng.median().rename("median_15m_range_usd_full (for contrast)")

qual = pd.concat([SPREAD.reindex(SESSIONS.session_id), med_l3, med_full,
                  hit_full.hit_rate.rename("hit_rate_full"), hit_l3.hit_rate.rename("hit_rate_l3")], axis=1)
qual["range_test (≥ 4×spread, l3)"] = qual["median_15m_range_usd_l3"] >= 4 * qual.spread_usd
qual["qualifies (full hit rate)"] = qual["range_test (≥ 4×spread, l3)"] & (qual.hit_rate_full >= MIN_HIT)
qual["qualifies (l3 hit rate)"] = qual["range_test (≥ 4×spread, l3)"] & (qual.hit_rate_l3 >= MIN_HIT)
qual.round(3)
""")

md(r"""
## 8. ATR(H1) % thresholds by session: P90 and P97, both histories (policy rules 2 and 3)

For each session, the distribution is the ATR(H1) % of every H1 bar whose UTC open hour falls in that session (the first 13 bars, with no ATR yet, are left out). Percentiles use linear interpolation (the numpy/pandas default). **Full** = every H1 bar in the file. **Last 3 years** = H1 bars that open from 2023-02-01 to 2026-01-31 UTC.

Rule 3 compares the live ATR(H1) % with these numbers: ≤ P90, the level stands; > P90, it drops one level; > P97, Stand aside.

The last two columns show what each history implies for the recent market: the share of last-3-year H1 bars that would have been above the **full-history** P90 and P97. If the two histories agreed, these would be about 10 % and 3 %.
""")
code(r"""
atr_ok = h1.dropna(subset=["ATR_pct"])
atr_l3 = atr_ok[(atr_ok.index >= L3_START) & (atr_ok.index < L3_END)]

def pct_table(d, tag):
    g = d.groupby("session_id", observed=False)["ATR_pct"]
    return pd.DataFrame({f"h1_bars_{tag}": g.size(), f"p50_{tag}": g.quantile(0.50),
                         f"p90_{tag}": g.quantile(0.90), f"p97_{tag}": g.quantile(0.97)})

thr = pd.concat([pct_table(atr_ok, "full"), pct_table(atr_l3, "l3")], axis=1)
over = atr_l3.join(thr[["p90_full", "p97_full"]], on="session_id")
g = over.groupby("session_id", observed=False)
thr["l3 share > p90_full"] = g.apply(lambda x: (x.ATR_pct > x.p90_full).mean())
thr["l3 share > p97_full"] = g.apply(lambda x: (x.ATR_pct > x.p97_full).mean())
assert int(thr.h1_bars_full.sum()) == len(atr_ok)
thr.round(4)
""")
code(r"""
# Context: the most recent ATR(H1) % in the file, and by year (median over all sessions)
print("Last H1 bar in file:", atr_ok.index[-1], f"ATR% = {atr_ok.ATR_pct.iloc[-1]:.4f}")
yr = atr_ok.groupby(atr_ok.index.year).agg(median_atr_pct=("ATR_pct", "median"), median_atr_usd=("ATR14", "median"))
yr.T.round(3)
""")

md(r"""
## 9. Build the session summary (written to `docs/data/session_summary.json` + CSV copy in section 12)

This file is the only thing the page takes from the big data. It holds **computed results per session, never rows** (hard rule 4). It carries both histories; which one the policy uses is recorded in the insight register and in `policy_history`: **full**, chosen by the Head of Trading Operations on 12 Dec 2026. The page applies `min_hit_rate` and `spread_usd` from the Sheet in code, so a threshold change in the Sheet (logged in `change_log`) takes effect without rerunning this notebook. The `qualifies_*` fields are this notebook's result at the Sheet's starting values, kept for reference and for the check in the test log.
""")
code(r"""
import json
OUT = Path("../docs/data"); OUT.mkdir(parents=True, exist_ok=True)
POLICY_HISTORY = "full"   # chosen by the Head of Trading Operations, 12 Dec 2026 (insight register)

def r(x, k=4):
    return None if pd.isna(x) else round(float(x), k)

sess_rows = []
for s in SESSIONS.itertuples():
    sid = s.session_id
    hist = {}
    for tag, ht, sfx in (("full", hit_full, "full"), ("last_3y", hit_l3, "l3")):
        hist[tag] = {"zone_touches": int(ht.loc[sid, "touches"]), "reversals": int(ht.loc[sid, "reversals"]),
                     "hit_rate": r(ht.loc[sid, "hit_rate"]), "h1_bars": int(thr.loc[sid, f"h1_bars_{sfx}"]),
                     "atr_pct_p50": r(thr.loc[sid, f"p50_{sfx}"]), "atr_pct_p90": r(thr.loc[sid, f"p90_{sfx}"]),
                     "atr_pct_p97": r(thr.loc[sid, f"p97_{sfx}"])}
    sess_rows.append({"session_id": sid, "session_name": s.session_name, "start_utc": int(s.start_utc), "end_utc": int(s.end_utc),
                      "clean_15m_bars": int(counts[sid]),
                      "median_15m_range_usd_l3": r(qual.loc[sid, "median_15m_range_usd_l3"], 2),
                      "spread_usd_at_build": float(SPREAD[sid]),
                      "qualifies_full_at_build": bool(qual.loc[sid, "qualifies (full hit rate)"]),
                      "qualifies_last_3y_at_build": bool(qual.loc[sid, "qualifies (l3 hit rate)"]),
                      **hist})

summary = {
    "summary_version": "1.0",
    "built_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    "source": {"dataset": "XAU/USD Gold Price Historical Data (2004-2026), novandraanugrah, Kaggle (CC0)",
               "file": CSV.name, "sha256": sha256(CSV), "raw_rows": len(raw), "clean_rows": len(clean),
               "first_bar_utc": clean.utc.min().isoformat(), "last_bar_utc": clean.utc.max().isoformat(),
               "clock_rule": "server < 2020-10-25: NY+7; from 2020-10-25: Europe/Athens (UTC+2/+3, EU DST)"},
    "histories": {"full": {"from_utc": clean.utc.min().isoformat(), "to_utc": clean.utc.max().isoformat()},
                  "last_3y": {"from_utc": L3_START.isoformat(), "to_utc_exclusive": L3_END.isoformat()}},
    "policy_history": POLICY_HISTORY,
    "metric": {"name": "ATR(H1) %", "definition": "Wilder 14-period ATR on UTC-hour H1 bars, as % of the H1 close",
               "percentile_method": "linear interpolation"},
    "hit_rate_definition": ("First touch of a live H1 3/3-fractal zone from its approach side; reversal = move of 1 x ATR(H1) "
                            "from the near edge within 48 x 15-min bars before any 15-min close > 0.25 x ATR(H1) beyond the far edge"),
    "hit_rate_label": "session reversal rate under the desk's rule",
    "hit_rate_limit": ("Placebo check (notebook section 11): zones shifted 1-3 x ATR score as high or higher, so the rate reflects how the outcome rule behaves in each session, not zone skill. Kept as the qualifier by decision of the Head of Trading Operations, 12 Dec 2026."),
    "build_parameters": {"min_hit_rate": MIN_HIT, "typical_range": "median 15-min High-Low, last 3 years", "range_multiple_of_spread": 4},
    "sessions": sess_rows,
}
print("summary built; written to disk in section 12 after the checks")
""")

md(r"""
## 10. Controlled change test: `min_hit_rate` 0.50 → 0.55

**Prediction (written on 12 Dec 2026, before the cells below were first run):**

1. Nothing upstream changes: touches, reversals, hit rates, ATR% percentiles and typical ranges are identical, because `min_hit_rate` only enters the qualification test.
2. **Full history (the policy history):** qualifying sessions go from {london_open, london_mid, ldn_ny_overlap} to **{ldn_ny_overlap}** alone. london_open (0.501) and london_mid (0.537) fall below 0.55; overlap (0.611) stays.
3. **Last 3 years (for contrast):** from {london_open, ldn_ny_overlap} to **{ldn_ny_overlap}**; london_open (0.520) drops.
4. **Budget (rule 5, Sheet `risk_full_gbp`, no live ATR or notes applied):** at 0.50 the plan funds overlap £3,000, london_mid £2,000, london_open £2,000 (in hit-rate order), so **£7,000** committed and £3,000 unused. At 0.55 only overlap is funded: **£3,000** committed and £7,000 unused.

The test reruns the qualification and the budget split with the one value changed. Everything else is held fixed.
""")
code(r"""
RISK_FULL = pd.Series({"asia_early": 1000, "tokyo": 1500, "london_open": 2000, "london_mid": 2000,
                       "ldn_ny_overlap": 3000, "ny_pm": 1500, "ny_late": 0})
ENABLED = pd.Series(True, index=RISK_FULL.index); ENABLED["ny_late"] = False
BUDGET = 10_000

def plan(min_hit, hist="full"):
    hr = (hit_full if hist == "full" else hit_l3).hit_rate
    rng_ok = med_l3 >= 4 * SPREAD
    q = (hr >= min_hit) & rng_ok & ENABLED
    # rule 5: fund in order of hit rate; tie -> lower spread / typical range
    order_ = pd.DataFrame({"hr": hr, "ratio": SPREAD / med_l3})[q].sort_values(["hr", "ratio"], ascending=[False, True]).index
    left, out = BUDGET, {}
    for sid in RISK_FULL.index:
        out[sid] = ("Stand aside", 0, "does not qualify" if ENABLED[sid] else "enabled FALSE")
    for sid in order_:
        full, half = RISK_FULL[sid], RISK_FULL[sid] / 2
        if full <= left:
            out[sid] = ("Trade full", full, ""); left -= full
        elif half <= left:
            out[sid] = ("Trade reduced", half, "budget used"); left -= half
        else:
            out[sid] = ("Stand aside", 0, "budget used")
    df = pd.DataFrame(out, index=["level", "risk_gbp", "reason"]).T
    return df, BUDGET - left

rows = []
for mh in (0.50, 0.55):
    for hist in ("full", "last_3y"):
        df, used = plan(mh, hist)
        rows.append({"min_hit_rate": mh, "history": hist,
                     "qualifying": ", ".join(df.index[df.reason == ""]) or "none",
                     "committed_gbp": int(used), "unused_gbp": int(BUDGET - used)})
change_test = pd.DataFrame(rows)
change_test
""")
code(r"""
base, _ = plan(0.50); changed, _ = plan(0.55)
display(base.join(changed, suffixes=(" @0.50", " @0.55")))
pred = {(0.50, "full"): 7000, (0.55, "full"): 3000}
for (mh, hist), want in pred.items():
    got = int(change_test.query("min_hit_rate == @mh and history == @hist").committed_gbp.iloc[0])
    print(f"min_hit_rate {mh}, {hist}: predicted £{want:,}, got £{got:,} ->", "MATCH" if got == want else "MISMATCH")
""")

md(r"""
## 11. Checks

### Check 1 (independent source): recount ATR(H1) % from the vendor's own 1-hour file

Section 8 builds H1 bars by grouping the cleaned **15-minute** bars. This check skips that step. It loads `XAU_1h_data.csv`, a separate file in the same archive that the vendor aggregated itself, and applies the same clock rule and cleaning steps. It then computes Wilder ATR(14) % and the per-session percentiles again. If the two routes agree to within a few thousandths of a percentage point, the 15-min → H1 aggregation and the session assignment are confirmed.
""")
code(r"""
CSV1H = RAW / "XAU_1h_data.csv"
if not CSV1H.exists():
    zipfile.ZipFile(ZIP).extract(CSV1H.name, RAW)
v = pd.read_csv(CSV1H, sep=";")
v["server_time"] = pd.to_datetime(v["Date"], format="%Y.%m.%d %H:%M")
vs = v["server_time"]
v["utc"] = ((vs - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="raise", nonexistent="raise").dt.tz_convert("UTC")
            .where(vs < CUTOFF, vs.dt.tz_localize("Europe/Athens", ambiguous="raise", nonexistent="raise").dt.tz_convert("UTC")))
vny = v["utc"].dt.tz_convert("America/New_York"); vh, vd = vny.dt.hour, vny.dt.day_of_week
v_closed = (vh == 17) | ((vd == 4) & (vh >= 17)) | (vd == 5) | ((vd == 6) & (vh < 18))
v_flat = (v.Open == v.High) & (v.High == v.Low) & (v.Low == v.Close) & ~v_closed
v1 = v[~v_closed & ~v_flat].set_index("utc")
print(f"1h file: {len(v):,} rows; closed-hour {int(v_closed.sum())}, flat {int(v_flat.sum())}; kept {len(v1):,} "
      f"(H1 bars built from 15-min: {len(h1):,})")

vpc = v1.Close.shift(1)
vtr = pd.concat([v1.High - v1.Low, (v1.High - vpc).abs(), (v1.Low - vpc).abs()], axis=1).max(axis=1)
vtr.iloc[0] = v1.High.iloc[0] - v1.Low.iloc[0]
v1 = v1.assign(ATR_pct=100 * wilder_atr(vtr) / v1.Close, session_id=v1.index.hour.map(hour_to_session).astype(order)).dropna(subset=["ATR_pct"])
v1_l3 = v1[(v1.index >= L3_START) & (v1.index < L3_END)]
chk = pd.concat([pct_table(v1, "full"), pct_table(v1_l3, "l3")], axis=1)
cmp_ = pd.DataFrame({f"{c} (15m→H1)": thr[c] for c in ["p90_full", "p97_full", "p90_l3", "p97_l3"]})
for c in ["p90_full", "p97_full", "p90_l3", "p97_l3"]:
    cmp_[f"{c} (1h file)"] = chk[c]
    cmp_[f"{c} diff"] = chk[c] - thr[c]
print("max |difference| in any percentile:", round(float(cmp_.filter(like="diff").abs().max().max()), 4), "percentage points")
cmp_.round(4)
""")
code(r"""
# Where the two routes differ in bar count: hours present in one source but not the other
both = h1.index.intersection(v1.index)
print(f"hours in both: {len(both):,} | only in 15m→H1: {len(h1.index.difference(v1.index)):,} | only in 1h file: {len(v1.index.difference(h1.index)):,}")
j = h1.loc[both, ["High", "Low", "Close"]].join(v.set_index("utc").loc[both, ["High", "Low", "Close"]], suffixes=("", "_1h"))
print("hours with identical High, Low and Close:", f"{((j.High == j.High_1h) & (j.Low == j.Low_1h) & (j.Close == j.Close_1h)).mean():.2%}")
""")

md(r"""
### Check 2: one zone touch worked through by hand

The cell below takes one resolved touch (the first reversal in `ldn_ny_overlap` in 2025). It prints the raw rows a reader needs, with **server times**, so each line can be found in `XAU_15m_data.csv` and checked against the rule step by step: the swing, the zone band, the go-live time, the touch, the ATR used, the target and failure levels, and the outcome bar.
""")
code(r"""
ex = touches[(touches.session_id == "ldn_ny_overlap") & (touches.outcome == "reversal") & (touches.touch_utc.dt.year == 2025)].iloc[0]
zi = h1.index.get_loc(ex.swing_bar)
to_server = lambda ts: raw.set_index("utc").loc[ts, "server_time"] if ts in raw.utc.values else "(not a 15-min bar open)"
print(f"Zone kind: {ex.kind}; swing H1 bar opens {ex.swing_bar} UTC")
print("H1 bars around the swing (swing in the middle row; it must be the strict extreme of the 7):")
display(h1.iloc[zi - 3: zi + 4][["Open", "High", "Low", "Close"]])
live = h1.index[zi + 3] + pd.Timedelta(hours=1)
print(f"Zone band: near edge {ex.near:.2f}, far edge {ex.far:.2f}; live from {live} UTC (close of the 3rd H1 bar after the swing)")

ti = clean.index[clean.utc == ex.touch_utc][0]
hpos = h1.index.get_indexer([ex.touch_utc - pd.Timedelta(hours=1)], method="pad")[0]
print(f"ATR(H1) used: ${ex.atr_usd:.2f}, from the H1 bar opening {h1.index[hpos]} UTC (last closed before the touch)")
sign = -1 if ex.kind == "resistance" else 1
target = ex.near + sign * ex.atr_usd
fail = ex.far - sign * 0.25 * ex.atr_usd
print(f"Target (reversal): {'Low <=' if sign < 0 else 'High >='} {target:.2f}; failure: a Close {'>' if sign < 0 else '<'} {fail:.2f}")
w = clean.loc[ti - 1: ti + WIN - 1, ["server_time", "utc", "Open", "High", "Low", "Close"]].copy()
w["step"] = ["prev close (approach side)"] + ["touch"] + [""] * (len(w) - 2)
hitbar = w.index[(w.Low <= target) if sign < 0 else (w.High >= target)]
hitbar = hitbar[hitbar >= ti][0]
w.loc[hitbar, "step"] = "target reached -> reversal"
print(f"Closes from touch to target bar: min {w.loc[ti:hitbar].Close.min():.2f}, max {w.loc[ti:hitbar].Close.max():.2f} "
      f"(no failure if all on the right side of {fail:.2f})")
w.loc[ti - 1: hitbar]
""")

md(r"""
### Check 3: placebo baseline (do the zones beat random levels?)

Method agreed with the Head of Trading Operations, 12 Dec 2026. For every real zone, one placebo zone is made with the **same band width, go-live time and expiry**. It is shifted up or down (random sign) by a random **1–3 × ATR(H1)** taken at the swing bar. The placebo zones then go through **the identical `run_touches` code** (same touch rule, same 48-bar outcome, same tie rule). This is repeated over 5 seeds.

The outcome rule is not symmetric (a 1 × ATR target against a 0.25 × ATR close beyond the far edge), so a random level need not score 0.50. The placebo hit rate is the bar the real zones have to clear: **real − placebo** is the part of the hit rate that the fractal zones add.
""")
code(r"""
zone_atr = h1["ATR14"].reindex(zones.swing_bar).to_numpy()
pl_rows = []
for seed in range(5):
    rng_ = np.random.default_rng(seed)
    shift = rng_.choice([-1, 1], len(zones)) * rng_.uniform(1, 3, len(zones)) * zone_atr
    pz = zones.assign(near=zones.near + shift, far=zones.far + shift)[~np.isnan(zone_atr)]
    pt = run_touches(pz)
    for tag, d in (("full", pt), ("last_3y", pt[(pt.touch_utc >= L3_START) & (pt.touch_utc < L3_END)])):
        ht = hit_table(d)
        pl_rows += [{"seed": seed, "history": tag, "session_id": sid, "touches": int(ht.loc[sid, "touches"]),
                     "hit_rate": ht.loc[sid, "hit_rate"]} for sid in SESSIONS.session_id]
placebo = pd.DataFrame(pl_rows)
pl = placebo.groupby(["history", "session_id"], sort=False).agg(placebo_touches_per_seed=("touches", "mean"),
                                                                placebo_hit_rate=("hit_rate", "mean"),
                                                                placebo_seed_sd=("hit_rate", "std")).reset_index()
real = pd.concat([hit_full.assign(history="full"), hit_l3.assign(history="last_3y")]).reset_index()[["history", "session_id", "touches", "hit_rate"]]
cmp_pl = real.merge(pl, on=["history", "session_id"])
cmp_pl["real_minus_placebo"] = cmp_pl.hit_rate - cmp_pl.placebo_hit_rate
# standard error of the real hit rate (binomial), to judge whether the gap is more than noise
cmp_pl["se_real"] = np.sqrt(cmp_pl.hit_rate * (1 - cmp_pl.hit_rate) / cmp_pl.touches)
cmp_pl["gap_in_se"] = cmp_pl.real_minus_placebo / cmp_pl.se_real
cmp_pl.round(3)
""")
code(r"""
allp = placebo[placebo.history == "full"].groupby("seed").apply(lambda d: np.average(d.hit_rate, weights=d.touches))
allr = (touches.outcome[touches.outcome != "unresolved"] == "reversal").mean()
print(f"All sessions, full history: real hit rate {allr:.3f} vs placebo {allp.mean():.3f} (seed range {allp.min():.3f}–{allp.max():.3f})")
""")

md(r"""
**Reading check 3.** The real zones do not beat the placebo. Across all sessions the placebo scores higher, and in no session is the real rate significantly above it. The session pattern (the overlap highest, asia_early and ny_late lowest) appears just as clearly with random levels. So the hit rate measures how the desk's outcome rule pays off in each session's price behaviour. It is not evidence that fractal zones predict reversals.

**Decision (Head of Trading Operations, 12 Dec 2026):** keep the hit rate as rule 2's qualifier, relabelled *session reversal rate under the desk's rule*, and disclose this result on the page, in the memo and in the deck (insight register, insight 1). The zone definition was not changed after seeing this result, so there is no data snooping.
""")

md(r"""
## 12. Freeze and write the summary

The summary gains the placebo rate per session for both histories (mean of 5 seeds) and is marked frozen. Version 1.1 (12 Dec 2026) adds context for the tool's big-data questions: median ATR by year, support vs resistance rates and the full-history median range (the dollar-range trap). No v1.0 figure changed. From here on, a change to any figure in it is a new `summary_version` with a reason, in the same way as a threshold change (rule 7).
""")
code(r"""
plf = cmp_pl.set_index(["history", "session_id"])
for srow in summary["sessions"]:
    for tag in ("full", "last_3y"):
        srow[tag]["placebo_hit_rate"] = r(plf.loc[(tag, srow["session_id"]), "placebo_hit_rate"])
# v1.1 (12 Dec 2026): context the tool needs for the big-data questions in the test log. No v1.0 figure changes.
for srow in summary["sessions"]:
    srow["median_15m_range_usd_full"] = r(med_full[srow["session_id"]], 2)
res = touches[touches.outcome != "unresolved"]
summary["zone_kind_hit_rate_full"] = {k: r((g.outcome == "reversal").mean()) for k, g in res.groupby("kind")}
summary["atr_by_year"] = [{"year": int(y), "median_atr_pct": r(v.median_atr_pct), "median_atr_usd": r(v.median_atr_usd, 2),
                           "partial_year": bool(y in (2004, 2026))} for y, v in yr.iterrows()]
summary["summary_version"] = "1.1"
summary["frozen"] = True
summary["frozen_note"] = ("Gate passed 12 Dec 2026: summary frozen after checks 1-3 and the controlled change test. "
                          "v1.1 (12 Dec 2026) adds context fields for the tool's big-data questions (ATR by year, "
                          "support/resistance rates, full-history median range); no v1.0 figure changed.")
(OUT / "session_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

flat_rows = []
for s in sess_rows:
    row = {k: v for k, v in s.items() if k not in ("full", "last_3y")}
    for tag in ("full", "last_3y"):
        row.update({f"{tag}_{k}": v for k, v in s[tag].items()})
    flat_rows.append(row)
pd.DataFrame(flat_rows).to_csv(OUT / "session_summary.csv", index=False)
print("written:", *(p.name for p in OUT.iterdir()))
pd.DataFrame(flat_rows).set_index("session_id").T
""")

md(r"""
## 13. Backtest of the volatility brake (walk-forward, 2006 – Jan 2026)

**Question.** Policy rule 3 cuts a session one level when live ATR(H1) % at the 22:45 London decision is above the session's P90, and stands it aside above P97. Does that actually take risk off on the sessions that turn out most volatile?

**What is tested, and what is not.** The policy never says what to buy or sell (rule 6), so there is **no profit and loss here**: no trade rule is invented. The test only asks whether the sessions the policy cuts were more volatile than the ones it left alone.

**Method (approved 12 Dec 2026).**
* Every trading day from 2006 to Jan 2026 is replayed. A trading day opens at 23:00 UTC and trades if the market is open 3 h later.
* **Decision ATR:** the newest H1 bar closed by 22:45 London (21:45 UTC in summer) on the evening before. It is stale if that bar is more than 120 minutes of open market old, and then every session stands aside, as in rule 3.
* **Walk-forward thresholds:** P90/P97 of ATR(H1) % per session use only the years before the day's year. No day is judged with thresholds that saw it.
* **Volatility class per session:** "normal" (ATR ≤ P90), "cut" (P90 < ATR ≤ P97), "aside" (ATR > P97).
* **What happened:** the session's realised range that day, (highest High − lowest Low) / first Open, in % of price, from the clean 15-minute bars. Two readings:
  * the ratio to that session's median realised range in earlier years;
  * a "wide day": a range above that session's earlier-year P90.
* **The plan's exposure:** the three sessions that qualify today (london_open, london_mid, ldn_ny_overlap) at their Sheet risk, with levels from the rules above and the £10,000 budget. This is compared with the same three sessions always at full size. Qualification uses today's frozen result, not walk-forward; this is a stated limit.

**Prediction (written before running, in words only).**
* (a) Sessions in the "cut" class will have wider realised ranges than "normal" ones, and "aside" wider still, because volatility clusters.
* (b) The plan will put a smaller share of its risk on wide days than "always full" does.
* (c) The plan will still have some risk on wide days, because ATR at 22:45 cannot see news that arrives later.
""")
code(r"""
BT_START = 2006

def ny_closed_idx(ts):
    ny = ts.tz_convert("America/New_York"); hh, dd = ny.hour, ny.day_of_week
    return (hh == 17) | ((dd == 4) & (hh >= 17)) | (dd == 5) | ((dd == 6) & (hh < 18))

opens = pd.date_range("2004-06-11 23:00", "2026-01-29 23:00", freq="D", tz="UTC")
opens = opens[~ny_closed_idx(opens + pd.Timedelta(hours=3))]
days = pd.DataFrame({"open_utc": opens})
days["key"] = (days.open_utc + pd.Timedelta(hours=1)).dt.tz_convert(None).dt.normalize()
days["year"] = days.key.dt.year
local = days.open_utc.dt.tz_convert(None).dt.normalize() + pd.Timedelta(hours=22, minutes=45)
days["deadline_utc"] = local.dt.tz_localize("Europe/London").dt.tz_convert("UTC")
days = days[days.year >= BT_START].reset_index(drop=True)

# decision ATR: newest H1 bar closed by the deadline
h1c = h1.dropna(subset=["ATR_pct"])
close_t = h1c.index + pd.Timedelta(hours=1)
pos = close_t.searchsorted(pd.DatetimeIndex(days.deadline_utc), side="right") - 1   # time-aware (no unit mixing)
days["atr_pct"] = h1c.ATR_pct.to_numpy()[pos]
days["bar_close_utc"] = close_t[pos]
assert ((days.deadline_utc - days.bar_close_utc) >= pd.Timedelta(0)).all()
# Decision bars more than 4 days old come from holes in the vendor file, not from weekends or holidays. Rule 3 makes them stale.
old_bar = days[(days.deadline_utc - days.bar_close_utc) > pd.Timedelta(days=4)]
print("decisions whose newest bar is more than 4 days old (holes in the vendor file):")
print(old_bar.groupby("bar_close_utc").open_utc.agg(["min", "max", "size"]).to_string())

def open_minutes(a, b):
    if b <= a:
        return 0
    grid = pd.date_range(a, b, freq="5min", inclusive="left")
    return int((~ny_closed_idx(grid)).sum()) * 5

age_h = (days.deadline_utc - days.bar_close_utc).dt.total_seconds() / 3600
days["age_open_min"] = [open_minutes(a, b) if g > 2 else int(g * 60) for a, b, g in zip(days.bar_close_utc, days.deadline_utc, age_h)]
days["stale"] = days.age_open_min > 120

# walk-forward P90 / P97 per session (only years before the day's year)
wf = {}
for Y in range(BT_START, 2027):
    past = h1c[h1c.index < pd.Timestamp(f"{Y}-01-01", tz="UTC")]
    wf[Y] = past.groupby("session_id", observed=True).ATR_pct.quantile([0.90, 0.97]).unstack()

print(f"trading days replayed: {len(days):,} ({days.key.min():%d %b %Y} – {days.key.max():%d %b %Y}); stale decisions: {int(days.stale.sum())}")
print(f"decision bar age (open-market minutes): median {days.age_open_min.median():.0f}, max {days.age_open_min.max()}")
""")
code(r"""
# realised range per trading day and session, from the clean 15-minute bars
c2 = clean.assign(key=(clean.utc + pd.Timedelta(hours=1)).dt.tz_convert(None).dt.normalize())
real_rng = (c2.groupby(["key", "session_id"], observed=True)
              .agg(o=("Open", "first"), hi=("High", "max"), lo=("Low", "min"), n=("Close", "size"))
              .reset_index())
real_rng["range_pct"] = 100 * (real_rng.hi - real_rng.lo) / real_rng.o
real_rng["year"] = real_rng.key.dt.year

base = []
for Y in range(BT_START, 2027):
    past = real_rng[real_rng.year < Y].groupby("session_id", observed=True).range_pct
    base.append(pd.DataFrame({"year": Y, "med_prior": past.median(), "p90_prior": past.quantile(0.90)}))
base = pd.concat(base).reset_index()

ds = days[["key", "year", "atr_pct", "stale"]].merge(real_rng, on=["key", "year"], how="inner").merge(base, on=["session_id", "year"])
ds["p90"] = [wf[y].loc[s, 0.90] for y, s in zip(ds.year, ds.session_id)]
ds["p97"] = [wf[y].loc[s, 0.97] for y, s in zip(ds.year, ds.session_id)]
ds["vol_class"] = np.select([ds.atr_pct > ds.p97, ds.atr_pct > ds.p90], ["aside", "cut"], "normal")
ds["ratio"] = ds.range_pct / ds.med_prior
ds["wide_day"] = ds.range_pct > ds.p90_prior
print(f"session-days with a decision and a realised range: {len(ds):,}")
""")
md(r"""
### Part A: does the class at 22:45 predict how wide the session turned out?

All six enabled sessions (ny_late is disabled), stale decisions excluded. The ratio is the session's realised range divided by its own median range in earlier years: 1.00 means a typical day for that session.
""")
code(r"""
en = ds[(ds.session_id != "ny_late") & ~ds.stale]
cls = ["normal", "cut", "aside"]
brake = (en.groupby("vol_class").agg(session_days=("ratio", "size"), median_ratio=("ratio", "median"),
                                     mean_ratio=("ratio", "mean"), wide_day_share=("wide_day", "mean"))
           .reindex(cls))
brake["share_of_session_days"] = brake.session_days / brake.session_days.sum()
display(brake.round(3))
by_sess = en.pivot_table(index="session_id", columns="vol_class", values="ratio", aggfunc="median", observed=True).reindex(columns=cls)
print("Median ratio by session and class:")
display(by_sess.round(3))
by_year = en.pivot_table(index="year", columns="vol_class", values="wide_day", aggfunc="mean").reindex(columns=cls)
print("Wide-day share by year and class (years where a class is empty show NaN):")
display(by_year.round(3))
""")
md(r"""
### Part B: the plan's exposure, against "always full"

The three sessions that qualify today, at their Sheet risk. The plan applies rule 3 (cut / aside / stale) and the £10,000 budget. "Always full" puts each at full risk every trading day.
""")
code(r"""
QUAL = ["london_open", "london_mid", "ldn_ny_overlap"]
q = ds[ds.session_id.isin(QUAL)].copy()
q["level"] = np.where(q.stale | (q.vol_class == "aside"), 0, np.where(q.vol_class == "cut", 1, 2))
hit_rank = hit_full.hit_rate.reindex(QUAL)
plan_risk = []
for key, g in q.groupby("key"):
    left = BUDGET
    for idx in g.assign(hr=g.session_id.map(hit_rank)).sort_values("hr", ascending=False).index:
        sid, lvl = q.at[idx, "session_id"], q.at[idx, "level"]
        full, half = RISK_FULL[sid], RISK_FULL[sid] / 2
        if lvl == 2 and full <= left:
            r_ = full
        elif lvl >= 1 and half <= left:
            r_ = half
        else:
            r_ = 0
        left -= r_
        plan_risk.append((idx, r_))
q["risk_plan"] = pd.Series(dict(plan_risk))
q["risk_full"] = q.session_id.map(RISK_FULL)

def exposure(col):
    r_ = q[col]
    return pd.Series({"total_risk_gbp_m": r_.sum() / 1e6, "share_on_wide_days": r_[q.wide_day].sum() / r_.sum(),
                      "risk_weighted_mean_ratio": np.average(q.ratio, weights=r_)})

expo = pd.DataFrame({"always full": exposure("risk_full"), "the plan": exposure("risk_plan")})
display(expo.round(4))
cut_days = q[q.level < 2]
print(f"session-days the plan cut or stood aside: {len(cut_days):,} of {len(q):,} ({len(cut_days) / len(q):.1%})")
print(f"wide days among them: {cut_days.wide_day.mean():.1%}  |  wide days among the rest: {q[q.level == 2].wide_day.mean():.1%}")
wide = q[q.wide_day]
print(f"wide days in these sessions: {len(wide):,}; the plan was at full size on {(wide.level == 2).mean():.1%} of them")
""")

md(r"""
### Part C: what a four-week pilot can show (sets the scorecard ranges)

The pilot runs for four weeks, about 20 trading days. The 20-year replay is cut into consecutive 20-day blocks, and each scorecard measure is computed per block for the three qualifying sessions. That gives the range a working brake produces over four weeks, so the pass lines are set from data, not chosen by hand.
""")
code(r"""
qb = q.merge(days[["key"]].reset_index().rename(columns={"index": "day_i"}), on="key")
qb["block"] = qb.day_i // 20
rows = []
for b, g in qb.groupby("block"):
    if g.key.nunique() < 20:
        continue                                   # the last, incomplete block
    cut, full = g[g.level < 2], g[g.level == 2]
    rows.append(dict(block=b, start=g.key.min(), n=len(g), n_cut=len(cut),
                     med_cut=cut.ratio.median() if len(cut) else np.nan,
                     med_full=full.ratio.median() if len(full) else np.nan,
                     plan_wide=g.risk_plan[g.wide_day].sum() / g.risk_plan.sum() if g.risk_plan.sum() else np.nan,
                     full_wide=g.risk_full[g.wide_day].sum() / g.risk_full.sum()))
B = pd.DataFrame(rows)
c5 = B[B.n_cut >= 5]
both = B.dropna(subset=["med_cut", "med_full"])
fw = B[B.full_wide > 0]
allcut = B[B.n_cut >= 0.9 * B.n]
print(f"4-week blocks: {len(B)} | first starts {B.start.min():%d %b %Y}, last {B.start.max():%d %b %Y}")
print(f"blocks with no cut or stood-aside session-day: {(B.n_cut == 0).sum()}")
print(f"M1 (judged when >= 5 cut session-days; {len(c5)} blocks): median ratio of cut days "
      f"P10 {c5.med_cut.quantile(.1):.2f}, P50 {c5.med_cut.median():.2f}, P90 {c5.med_cut.quantile(.9):.2f}; "
      f"> 1.00 in {(c5.med_cut > 1).mean():.1%}")
print(f"M2 (blocks with both cut and full days: {len(both)}): cut median > full median in "
      f"{(both.med_cut > both.med_full).sum()} ({(both.med_cut > both.med_full).mean():.1%})")
print(f"M3: plan share on wide days <= always-full in {(B.plan_wide <= B.full_wide + 1e-12).sum()} of {len(B)} "
      f"({(B.plan_wide <= B.full_wide + 1e-12).mean():.1%}); strictly lower in {(fw.plan_wide < fw.full_wide - 1e-12).sum()} "
      f"of {len(fw)} blocks with a wide day")
print(f"   plan share P50 {B.plan_wide.median():.3f}, P90 {B.plan_wide.quantile(.9):.3f} | "
      f"always-full P50 {B.full_wide.median():.3f}, P90 {B.full_wide.quantile(.9):.3f}")
print(f"blocks like today (>= 90% of session-days cut or aside): {len(allcut)}; their cut-day median ratio "
      f"P10 {allcut.med_cut.quantile(.1):.2f}, P50 {allcut.med_cut.median():.2f}")
""")

md(r"""
### Reading the backtest (written after the run)

* **Prediction (a): confirmed.** Session-days in the "cut" class had a median realised range of 1.69× the session's usual, and "aside" 2.29×, against 0.88× for "normal". Wide days (above the session's earlier P90) were 4.9 % of normal days, 29.9 % of cut days and 63.4 % of aside days. The order holds in every one of the six sessions.
* **Prediction (b): confirmed.** The plan puts **5.1 %** of its risk on wide days, against **8.8 %** for always-full, and commits 12 % less risk in total (£31.6m vs £35.9m over 20 years).
* **Prediction (c): confirmed, and it is the limit.** Of 1,358 wide days in the three sessions, the plan was still at full size on **40.2 %**. A volatility reading at 22:45 cannot see what happens later. The brake works on average but does not remove wide days.
* **Scorecard ranges (Part C, approved by the user 12 Dec 2026).** Over 200 four-week blocks, a working brake's cut days were wider than usual (M1 > 1.00×) in 88 % of the blocks with at least 5 cut session-days (P10 0.99×, median 1.49×, P90 2.02×); cut days were wider than full days (M2) in 81 % of the 117 blocks with both; and the plan's share of risk on wide days was at or below always-full (M3) in 77 %. So the pilot is judged pass/fail on M1 plus the three process checks, a fail means "review", not "refuse", and M2 and M3 are reported for information. Four weeks cannot prove the brake; 80 of 200 blocks had no cut day at all.
* **What it does not show.** Nothing here says the plan makes money: no trade rule exists (rule 6), so none was invented.
* **Data limits found.** The vendor file has two holes: no bars from 13 Sep to 14 Oct 2025, or from 13 to 22 Jan 2026 (also missing from the 1-hour file). The policy treats those decisions as stale (Stand aside). Some years have no "cut" or "aside" days at all (e.g. 2017–18), because those years were calm against earlier history. Qualification uses today's result, not walk-forward.
""")

md(r"""
## 14. Scheduled events: which releases widen gold sessions? (rule 8 evidence)

**Question.** Rule 8 lets the Head of Trading Operations stand a session aside (High) or cap it at Trade reduced (Medium) when a scheduled release falls inside it. Which releases deserve which rating, on 20 years of data?

**Event dates (official publishers only, nothing inferred).** `data/events/release_dates.csv`, built by `notebook/tools/build_event_dates.py` from:
* **BLS** archive pages (US jobs report and CPI), saved from a browser on 13 Dec 2026 because bls.gov refuses scripts. The release date is in each archive link; the time is the BLS's standard 8:30 a.m. New York release (not read per release; a limit).
* **Federal Reserve** FOMC calendars: scheduled meetings only (conference calls, unscheduled meetings and notation votes excluded); the time is read from each statement ("For release at 2:00 p.m."). Statements before 2016 say only "For immediate release", with no time: they are not used for the rating, and are shown separately as a check (placed in the New York afternoon).
* **ECB** monetary policy decision releases: the time is the press-conference start stated in each release.
* Not tested: the Bank of England (its history lists only the dates Bank Rate *changed*, which would select eventful days) and the BEA (GDP, PCE: no machine-readable date list found). No dates were guessed for them.

**Method (approved by the user, 13 Dec 2026).** Each release is placed in the trading day and session that contain its UTC time. The measure is the §13 session-day ratio: realised range ÷ the session's median range in earlier years (1.00 = a typical day). Compared with the same session on days with none of the tested releases. Rating, fixed before the run: event-day median ratio in the release session **≥ 1.5 → High**, **1.2–1.5 → Medium**, **< 1.2 → Low**; fewer than 30 event-days → "not enough data". Stale decisions and the disabled ny_late are excluded, as in §13.

**Predictions (written before the run).** (a) The US jobs report and US CPI widen the London–New York overlap clearly: Medium or High. (b) FOMC decisions widen the New York afternoon: Medium or High. (c) ECB decisions widen the overlap less than the US releases: Low or Medium. (d) Part of each effect is already caught by the 22:45 ATR brake, but most event days are not cut, so rule 8 adds cover the brake cannot give.
""")
code(r"""
EV_CSV = Path("../data/events/release_dates.csv")
ev = pd.read_csv(EV_CSV)
n0 = len(ev)
no_time = ev.release_utc.isna()
ev = ev[~no_time].copy()
ev["t"] = pd.to_datetime(ev.release_utc).dt.tz_localize("UTC")
in_range = (ev.t >= pd.Timestamp("2006-01-01", tz="UTC")) & (ev.t < pd.Timestamp("2026-01-31", tz="UTC"))
print(f"release rows read: {n0:,}; without a time (excluded): {int(no_time.sum())}; outside Jan 2006 – Jan 2026 (excluded): {int((~in_range).sum())}")
ev = ev[in_range].copy()
ev["key"] = (ev.t + pd.Timedelta(hours=1)).dt.tz_convert(None).dt.normalize()
ev["session_id"] = ev.t.dt.hour.map(hour_to_session)
print("release session by event type (count):")
display(pd.crosstab(ev.event_type, ev.session_id))

# session-days used by §13 Part A: enabled sessions, decision not stale
pool = ds[(ds.session_id != "ny_late") & ~ds.stale][["key", "session_id", "ratio", "wide_day", "vol_class"]].copy()
pool["session_id"] = pool.session_id.astype(str)
hit = ev.merge(pool, on=["key", "session_id"], how="left")
print(f"release session-days with no bar data or a stale decision (excluded): {int(hit.ratio.isna().sum())}")
hit = hit.dropna(subset=["ratio"])
event_keys = set(zip(hit.key, hit.session_id))
pool["any_event"] = [k in event_keys for k in zip(pool.key, pool.session_id)]

rng = np.random.default_rng(0)
def boot_ci(x, n=2000):
    x = np.asarray(x)
    meds = np.median(rng.choice(x, size=(n, len(x)), replace=True), axis=1)
    return np.quantile(meds, [0.025, 0.975])

def rate(n, med):
    if n < 30: return "not enough data"
    return "High" if med >= 1.5 else "Medium" if med >= 1.2 else "Low"

rows_ = []
for et, g in hit.groupby("event_type"):
    sid = g.session_id.mode().iloc[0]
    g = g[g.session_id == sid]
    base_ = pool[(pool.session_id == sid) & ~pool.any_event]
    lo, hi_ = boot_ci(g.ratio)
    rows_.append(dict(event_type=et, release_session=sid, event_days=len(g), event_median=g.ratio.median(), ci95_low=lo, ci95_high=hi_,
                      other_days_median=base_.ratio.median(), event_wide_share=g.wide_day.mean(), other_wide_share=base_.wide_day.mean(),
                      already_cut_at_2245=(g.vol_class != "normal").mean(), rating=rate(len(g), g.ratio.median())))
ratings = pd.DataFrame(rows_).set_index("event_type")
display(ratings.round(3))
ratings.round(4).to_csv("../data/events/event_test_results.csv")   # read by the deck (deck/build_deck.py)

# Check (not used for the rating): FOMC statements with no stated time, placed by date in the New York afternoon
fomc_nt = pd.read_csv(EV_CSV).query("event_type == 'FOMC rate decision' and time_basis.str.startswith('no time')", engine="python")
fk = pd.to_datetime(fomc_nt.local_date)
fk = fk[(fk >= "2006-01-01") & (fk < "2026-01-31")]
chk = pool[(pool.session_id == "ny_pm") & pool.key.isin(set(fk))]
print(f"FOMC statements without a stated time ({fk.min():%Y}–{fk.max():%Y}), ny_pm on the statement day: "
      f"{len(chk)} session-days, median ratio {chk.ratio.median():.3f}, wide-day share {chk.wide_day.mean():.1%}")
""")
code(r"""
# Spill-over: median ratio in every enabled session on the trading day of each release type
day_types = hit[["key", "event_type"]].drop_duplicates()
spill = day_types.merge(pool, on="key").pivot_table(index="event_type", columns="session_id", values="ratio", aggfunc="median")
spill.loc["(days with none of these releases)"] = pool[~pool.key.isin(set(hit.key))].groupby("session_id").ratio.median()
print("Median ratio by session on release days (the release session is in the table above):")
display(spill[[c for c in ["asia_early", "tokyo", "london_open", "london_mid", "ldn_ny_overlap", "ny_pm"] if c in spill.columns]].round(2))

# What rule 8 would add to the brake in the three qualifying sessions (§13 Part B): wide days the plan traded at full size
qq = q.copy(); qq["session_id"] = qq.session_id.astype(str)
rated = ratings[ratings.rating.isin(["High", "Medium"])]
flag = set((k, s) for k, s, et in zip(hit.key, hit.session_id, hit.event_type) if et in rated.index)
wide_full = qq[qq.wide_day & (qq.level == 2)]
covered = [(k, s) in flag for k, s in zip(wide_full.key, wide_full.session_id)]
print(f"wide days traded at full size in the qualifying sessions (§13): {len(wide_full):,}; "
      f"of these, on a release rated High or Medium: {sum(covered):,} ({np.mean(covered):.1%})")
fl = qq[[(k, s) in flag for k, s in zip(qq.key, qq.session_id)]]
print(f"qualifying session-days with a High/Medium release: {len(fl):,}; wide among them: {fl.wide_day.mean():.1%} "
      f"(all qualifying session-days: {qq.wide_day.mean():.1%})")
""")

md(r"""
### Reading the event test (written after the run)

| Release (session) | Event-days | Median ratio (95 % CI) | Other days | Wide-day share (other days) | Already cut at 22:45 | Rating |
|---|---|---|---|---|---|---|
| FOMC decision (New York afternoon) | 79 | **2.43** (2.22–2.73) | 0.98 | 53 % (10 %) | 4 % | **High** |
| US jobs report (overlap) | 231 | **1.46** (1.36–1.54) | 0.90 | 23 % (8 %) | 7 % | **Medium** |
| ECB decision (overlap) | 192 | 1.06 (0.98–1.15) | 0.90 | 14 % (8 %) | 9 % | Low |
| US CPI (overlap) | 237 | 1.05 (1.00–1.15) | 0.90 | 11 % (8 %) | 10 % | Low |

* **Prediction (a): half right.** The US jobs report widens the overlap (Medium; its confidence interval touches 1.5, so it sits near the High line). **US CPI does not**: 1.05×, rated Low. The prediction was wrong for CPI.
* **Prediction (b): confirmed, strongly.** FOMC days are the widest in the test: the New York afternoon runs at 2.4× its usual range and is a wide day more than half the time. The 2006–2015 statements, which state no time, give the same answer (2.45×, 54 % wide). But **ny_pm does not qualify today** (reversal rate 0.495 < 0.50), so this High rating does not change any current plan. It would matter if ny_pm ever qualified.
* **Prediction (c): confirmed.** ECB decisions barely move the overlap (Low).
* **Prediction (d): confirmed.** The 22:45 ATR brake had already cut only 4–10 % of these event-days: scheduled releases are mostly invisible to it. In the three qualifying sessions, rule 8 with these ratings would have flagged 45 of the 546 wide days the plan traded at full size (8 %). It helps, but it is not a cure for the 40 % miss in §13.
* **Spill-over.** On FOMC days, every other session is *quieter* than usual (0.66–0.86×): the market waits. On jobs-report days, London mid-morning is quieter (0.72×) before the release.
* **Limits.** The BLS release time is the standard 8:30 a.m. New York time, not read per release (the BLS schedule page, saved 13 Dec 2026, states 08:30 AM for every jobs report from Nov 2026 to Dec 2027). Bank of England and BEA releases are not tested, so a rating for them is a desk judgement, not evidence. The ratings are medians: a Low event can still produce a wide day.
""")

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, sys.argv[1])
print("written", sys.argv[1], len(C), "cells")
