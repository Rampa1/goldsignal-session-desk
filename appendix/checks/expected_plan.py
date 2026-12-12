"""Expected answer for the test log, worked out independently of the tool.

This is a second implementation of Decision Policy rules 2-5, written in Python from the policy text in CLAUDE.md.
It shares no code with docs/js/policy.js. It reads the same three inputs the tool reads: the published Sheet CSV,
docs/data/session_summary.json, and the Worker's /live figures (or a number typed with --atr). It covers the plan
for the next trading day as proposed now (not the re-check of a running day).

Run from the repository root:
    py appendix/checks/expected_plan.py                 # live ATR from the Worker
    py appendix/checks/expected_plan.py --atr 0.519     # a figure checked by hand
The result is printed and saved to appendix/test_runs/expected_<UTC time>.json, before the question is asked.
"""
import argparse
import csv
import io
import json
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
SHEET = ("https://docs.google.com/spreadsheets/d/e/2PACX-1vTsZ-1CebjYPSr0YpZwbn_KHDJ4PkV7hqnePJHsRhDwdef3eM08Gu"
         "vZD1P0R6YjA84wiTE512RGu2DY/pub?gid=1451192424&single=true&output=csv")
LIVE = "https://goldsignal-session-desk.jeynah.workers.dev/live"
BUDGET = 10_000
NY, UTC = ZoneInfo("America/New_York"), timezone.utc
NAMES = {2: "Trade full", 1: "Trade reduced", 0: "Stand aside"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "goldsignal-test-log"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def closed(t):
    ny = t.astimezone(NY)
    d, h = ny.weekday(), ny.hour
    return h == 17 or (d == 4 and h >= 17) or d == 5 or (d == 6 and h < 18)


def open_minutes(a, b):
    n, t = 0, a
    while t < b:
        n += 0 if closed(t) else 5
        t += timedelta(minutes=5)
    return n


def number(x):
    try:
        return float(str(x).strip())
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--atr", type=float, help="live ATR(H1) %% to use instead of the Worker's figure")
    ap.add_argument("--now", help="UTC time to plan from, e.g. 2026-12-13T12:00 (default: now)")
    a = ap.parse_args()
    now = datetime.fromisoformat(a.now).replace(tzinfo=UTC) if a.now else datetime.now(UTC)

    rows = list(csv.DictReader(io.StringIO(get(SHEET))))
    summ = json.loads((ROOT / "docs/data/session_summary.json").read_text(encoding="utf-8"))
    hist = summ["policy_history"]
    stats = {s["session_id"]: dict(s[hist], rng=s["median_15m_range_usd_l3"]) for s in summ["sessions"]}

    # Next trading day: the next 23:00 UTC at or after now; it trades if the market is open 3 h after the open.
    open_t = now.replace(hour=23, minute=0, second=0, microsecond=0)
    if open_t <= now:
        open_t += timedelta(days=1)
    trading = not closed(open_t + timedelta(hours=3))

    live = json.loads(get(LIVE))
    if a.atr is not None:
        atr, feed_ok, feed_note = a.atr, True, "typed with --atr"
    else:
        atr = live.get("atr_h1_pct")
        bc = live.get("newest_closed_bar_close_utc")
        bar_close = datetime.fromisoformat(bc.replace("Z", "+00:00")) if bc else None
        age = open_minutes(bar_close, now) if bar_close else None
        feed_ok = atr is not None and age is not None and age <= 120
        feed_note = f"Worker /live: ATR {atr} %, bar closed {bar_close}, {age} open-market minutes old"
    stale_rehearsal = any(r["live_override"].strip().lower() == "stale" for r in rows)
    rehearsal = any(r["live_override"].strip() or r["risk_budget_override"].strip() for r in rows)

    plan = []
    for r in rows:
        sid, s, why = r["session_id"], stats.get(r["session_id"]), []
        risk = number(r["risk_budget_override"]) or number(r["risk_full_gbp"]) or 0
        level = 2
        if r["enabled"].strip().upper() != "TRUE":
            level, why = 0, ["enabled FALSE"]
        else:
            if s["hit_rate"] < number(r["min_hit_rate"]):
                level = 0; why.append(f"rate {s['hit_rate']} < {r['min_hit_rate']}")
            if s["rng"] < 4 * number(r["spread_usd"]):
                level = 0; why.append(f"range {s['rng']} < 4 x {r['spread_usd']}")
            if level:
                ov = number(r["live_override"])
                x = ov if ov is not None else atr
                if not trading:
                    level = 0; why.append("no trading that day")
                elif stale_rehearsal:
                    level = 0; why.append("rehearsal stale")
                elif not feed_ok and ov is None:
                    level = 0; why.append("feed stale")
                elif x > s["atr_pct_p97"]:
                    level = 0; why.append(f"ATR {x} > P97 {s['atr_pct_p97']}")
                elif x > s["atr_pct_p90"]:
                    level = 1; why.append(f"ATR {x} > P90 {s['atr_pct_p90']}")
                else:
                    why.append(f"ATR {x} <= P90 {s['atr_pct_p90']}")
                note = r["notes"].strip()
                if note.startswith("STOP") and level:
                    level = 0; why.append("note STOP")
                elif note.startswith("CAP") and level == 2:
                    level = 1; why.append("note CAP")
        plan.append(dict(session_id=sid, want=level, risk_full=risk, hit=s["hit_rate"],
                         tie=number(r["spread_usd"]) / s["rng"], why=why))

    left = BUDGET
    for p in sorted([p for p in plan if p["want"]], key=lambda p: (-p["hit"], p["tie"])):
        if p["want"] == 2 and p["risk_full"] <= left:
            p["level"], p["risk"] = 2, p["risk_full"]
        elif p["risk_full"] / 2 <= left:
            p["level"], p["risk"] = 1, p["risk_full"] / 2
            if p["want"] == 2:
                p["why"].append("budget: half only")
        else:
            p["level"], p["risk"] = 0, 0; p["why"].append("budget used")
        left -= p["risk"]
    for p in plan:
        p.setdefault("level", 0); p.setdefault("risk", 0); p["level_name"] = NAMES[p["level"]]

    out = dict(computed_utc=now.isoformat(timespec="seconds"), trading_day_opens_utc=open_t.isoformat(),
               trading_day=trading, feed=feed_note, rehearsal=rehearsal, stale_rehearsal=stale_rehearsal,
               committed_gbp=sum(p["risk"] for p in plan),
               sessions=[{k: p[k] for k in ("session_id", "level_name", "risk", "why")} for p in plan])
    print(f"Expected plan for the trading day opening {open_t:%a %d %b %H:%M} UTC (computed {now:%d %b %H:%M} UTC)")
    print(f"  {feed_note}; trading day: {trading}; rehearsal: {rehearsal}")
    for p in out["sessions"]:
        print(f"  {p['session_id']:15} {p['level_name']:14} {p['risk']:>7,.0f}  {'; '.join(p['why'])}")
    print(f"  committed GBP {out['committed_gbp']:,.0f} of {BUDGET:,}")
    d = ROOT / "appendix/test_runs"
    d.mkdir(exist_ok=True)
    (d / f"expected_{now:%Y%m%dT%H%M%S}Z.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
