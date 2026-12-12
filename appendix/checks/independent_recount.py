"""Independent recount of headline big-data figures, using only the Python standard library.

No pandas, no numpy, no code shared with notebook/analysis.ipynb: the rules are re-implemented from their
written definitions (CLAUDE.md, notebook metric card) and the results compared with docs/data/session_summary.json.

Run from the repository root:
    py appendix/checks/independent_recount.py
"""
import csv
import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
CSV15 = ROOT / "data" / "raw" / "XAU_15m_data.csv"
SUMMARY = ROOT / "docs" / "data" / "session_summary.json"
NY, ATHENS, UTC = ZoneInfo("America/New_York"), ZoneInfo("Europe/Athens"), timezone.utc
CUTOFF = datetime(2020, 10, 25)
SESSION_OF_HOUR = {}
for sid, a, b in [("asia_early", 23, 1), ("tokyo", 1, 7), ("london_open", 7, 9), ("london_mid", 9, 12),
                  ("ldn_ny_overlap", 12, 16), ("ny_pm", 16, 21), ("ny_late", 21, 23)]:
    h = a
    while h != b:
        SESSION_OF_HOUR[h] = sid
        h = (h + 1) % 24


def to_utc(server: datetime) -> datetime:
    """Hybrid clock rule: before 2020-10-25 server = New York + 7 h; from then server = Europe/Athens local time."""
    if server < CUTOFF:
        return (server - timedelta(hours=7)).replace(tzinfo=NY).astimezone(UTC)
    return server.replace(tzinfo=ATHENS).astimezone(UTC)


def ny_closed(utc: datetime) -> bool:
    ny = utc.astimezone(NY)
    h, d = ny.hour, ny.weekday()  # Mon=0 .. Sun=6
    return h == 17 or (d == 4 and h >= 17) or d == 5 or (d == 6 and h < 18)


def percentile(sorted_vals, q):
    """Linear interpolation between closest ranks (the same definition as numpy's default)."""
    pos = (len(sorted_vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def main():
    raw = closed = flat = 0
    per_session = Counter()
    hours = {}  # hour start (UTC) -> [open, high, low, close]
    with open(CSV15, newline="") as f:
        rd = csv.reader(f, delimiter=";")
        next(rd)
        for date, o, h, l, c, _v in rd:
            raw += 1
            utc = to_utc(datetime.strptime(date, "%Y.%m.%d %H:%M"))
            o, h, l, c = float(o), float(h), float(l), float(c)
            if ny_closed(utc):
                closed += 1
                continue
            if o == h == l == c:
                flat += 1
                continue
            per_session[SESSION_OF_HOUR[utc.hour]] += 1
            key = utc.replace(minute=0)
            if key in hours:  # rows arrive in time order, so the first bar of the hour sets Open, the last sets Close
                bar = hours[key]
                bar[1] = max(bar[1], h); bar[2] = min(bar[2], l); bar[3] = c
            else:
                hours[key] = [o, h, l, c]

    # Wilder ATR(14) on the H1 bars, ATR% = 100 * ATR / close
    keys = sorted(hours)
    atr = None
    trs, rows = [], []
    for i, k in enumerate(keys):
        o, h, l, c = hours[k]
        tr = h - l if i == 0 else max(h - l, abs(h - hours[keys[i - 1]][3]), abs(l - hours[keys[i - 1]][3]))
        if i < 14:
            trs.append(tr)
            if i == 13:
                atr = sum(trs) / 14
        else:
            atr = (atr * 13 + tr) / 14
        if atr is not None:
            rows.append((k, 100 * atr / c))

    overlap = sorted(p for k, p in rows if SESSION_OF_HOUR[k.hour] == "ldn_ny_overlap")
    by_year = defaultdict(list)
    for k, p in rows:
        by_year[k.year].append(p)

    s = json.loads(SUMMARY.read_text(encoding="utf-8"))
    sess = {x["session_id"]: x for x in s["sessions"]}
    yr = {x["year"]: x["median_atr_pct"] for x in s["atr_by_year"]}
    clean = sum(per_session.values())

    checks = [
        ("raw rows", raw, s["source"]["raw_rows"]),
        ("closed-hour bars dropped", closed, 0),
        ("flat bars dropped", flat, 5191),
        ("clean rows", clean, s["source"]["clean_rows"]),
        *[(f"clean bars, {sid}", per_session[sid], sess[sid]["clean_15m_bars"]) for sid in sess],
        ("H1 bars", len(keys), None),
        ("ldn_ny_overlap ATR% P90 (full)", round(percentile(overlap, 0.90), 4), sess["ldn_ny_overlap"]["full"]["atr_pct_p90"]),
        ("ldn_ny_overlap ATR% P97 (full)", round(percentile(overlap, 0.97), 4), sess["ldn_ny_overlap"]["full"]["atr_pct_p97"]),
        *[(f"median ATR% {y}", round(statistics.median(by_year[y]), 4), yr[y]) for y in (2023, 2024, 2025, 2026)],
    ]
    print(f"{'figure':38} {'stdlib recount':>15} {'summary':>12}  match")
    for name, got, want in checks:
        ok = "n/a" if want is None else ("yes" if abs(got - want) < 1e-4 else "NO")
        print(f"{name:38} {got:>15,} {'' if want is None else format(want, ','):>12}  {ok}")


if __name__ == "__main__":
    main()
