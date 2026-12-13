"""Build data/events/release_dates.csv from official publisher pages (rule 8 evidence, notebook §14).

Every row comes from a page the publisher wrote; nothing is inferred from a rule such as "first Friday".
Raw pages are kept in data/raw/events/ (git-ignored):
  bls/  : Employment Situation and CPI archive pages, saved by the user from a browser on 13 Dec 2026
          (bls.gov refuses scripted downloads). The release date is in each archive link: empsit_MMDDYYYY.htm.
  fed/  : fomchistoricalYYYY.htm (2006-2020), fomccalendars.htm (2021-2026) and each scheduled meeting's statement,
          downloaded 13 Dec 2026. Scheduled meetings only (conference calls, unscheduled meetings and notation votes
          are excluded). Release time read from each statement ("For release at 2:00 p.m. EDT").
  ecb/  : the ECB's monetary policy decision lists per year and each decision press release, downloaded 13 Dec 2026.
          Time = the press conference start stated in each release ("starting at 14:30 CET today").

Run from the repository root:  .\\.venv\\Scripts\\python.exe notebook\\tools\\build_event_dates.py
"""
import html
import re
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "events"
OUT = ROOT / "data" / "events" / "release_dates.csv"
UA = {"User-Agent": "Mozilla/5.0 (research script)"}
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}


def text(p):
    s = Path(p).read_text(encoding="utf-8", errors="replace")
    s = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))


def get(url, dest):
    dest = Path(dest)
    if not dest.exists() or dest.stat().st_size == 0:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            dest.write_bytes(r.read())
        time.sleep(0.3)
    return dest


rows = []

# ---- BLS: US Employment Situation (jobs report) and CPI ----
bls_files = {"empsit": "US jobs report (Employment Situation)", "cpi": "US CPI"}
for code, name in bls_files.items():
    f = next(p for p in (RAW / "bls").glob("*.html") if ("Employment" in p.name) == (code == "empsit"))
    s = f.read_text(encoding="utf-8", errors="replace")
    dates = sorted(set(re.findall(rf"(?:archives|history)/{code}_(\d{{8}})\.(?:htm|pdf|txt)", s)))
    for d in dates:
        rows.append(dict(event_type=name, publisher="BLS", local_date=f"{d[4:]}-{d[:2]}-{d[2:4]}", local_time="08:30",
                         tz="America/New_York", time_basis="BLS standard 8:30 a.m. ET release (not read per release: bls.gov blocks scripts)",
                         source=f"bls.gov archive page saved 13 Dec 2026: {f.name}"))

# ---- Fed: scheduled FOMC meetings ----
def mon_no(txt):
    return next(i for name, i in MONTHS.items() if name[:3].lower() == txt[:3].lower())

def meeting_end(year, month_txt, days_txt):
    # "January 29-30", "Jan/Feb 31-1", "April 30-May 1", "March 18" -> the last day (statement day)
    mons = re.split(r"/", month_txt.strip())
    m = re.match(r"(\d+)(?:-(?:([A-Za-z]+)\s*)?(\d+))?", days_txt.strip())
    if not m:
        return None
    d1, mon2, d2 = m.groups()
    if mon2:
        mon = mon2
    elif d2 and int(d2) < int(d1):
        mon = mons[-1]
    else:
        mon = mons[0]
    return pd.Timestamp(year, mon_no(mon), int(d2 or d1))

fed = []
for y in range(2006, 2021):
    t = text(RAW / "fed" / f"fomchistorical{y}.htm")
    for m in re.finditer(rf"(\w+(?:/\w+)?) (\d+(?:-(?:\w+ )?\d+)?) (\(unscheduled\) )?(Meeting|Conference Call|Notation Vote)[^-]*- {y}", t):
        mon, days, unsch, kind = m.groups()
        if kind == "Meeting" and not unsch:
            fed.append(meeting_end(y, mon, days))
cal = (RAW / "fed" / "fomccalendars.htm").read_text(encoding="utf-8", errors="replace")
for blk in re.split(r"(?=<h4>\s*<a[^>]*>\d{4} FOMC Meetings)", cal):
    ym = re.search(r"(\d{4}) FOMC Meetings", blk)
    if not ym or not 2021 <= int(ym.group(1)) <= 2026:
        continue
    y = int(ym.group(1))
    for mon, days in re.findall(r'fomc-meeting__month[^>]*><strong>([^<]+)</strong></div>\s*<div class="fomc-meeting__date[^>]*>([^<]+)</div>', blk):
        if "unscheduled" in days.lower() or "notation" in days.lower():
            continue
        fed.append(meeting_end(y, mon.strip(), re.sub(r"[*\s]", "", days).replace("(", "")))
fed = sorted(set(d for d in fed if d is not None and d <= pd.Timestamp("2026-12-31")))
# statement links exactly as the Fed's own pages give them
links = {}
for f in (RAW / "fed").glob("fomc*.htm"):
    for href in re.findall(r'href="(/newsevents/press(?:releases)?/monetary/?(\d{8})a\.htm)"', f.read_text(encoding="utf-8", errors="replace")):
        links.setdefault(href[1], href[0])
for d in fed:
    ymd = d.strftime("%Y%m%d")
    url = "https://www.federalreserve.gov" + links.get(ymd, f"/newsevents/pressreleases/monetary{ymd}a.htm")
    try:
        t = text(get(url, RAW / "fed" / f"statement_{ymd}.htm"))
    except Exception as e:  # recorded, not guessed
        rows.append(dict(event_type="FOMC rate decision", publisher="Federal Reserve", local_date=d.date().isoformat(), local_time="",
                         tz="America/New_York", time_basis=f"statement not read: {e}", source=url))
        continue
    if "FOMC statement" not in t[:3000]:
        rows.append(dict(event_type="FOMC rate decision", publisher="Federal Reserve", local_date=d.date().isoformat(), local_time="",
                         tz="America/New_York", time_basis="page at this link is not an FOMC statement", source=url))
        continue
    tm = re.search(r"For (?:immediate )?release at (\d{1,2}):(\d{2}) ?([ap])\.m\. ?(EDT|EST|ET)", t, re.I)
    hhmm = f"{int(tm.group(1)) + (12 if tm.group(3).lower() == 'p' and int(tm.group(1)) != 12 else 0):02d}:{tm.group(2)}" if tm else ""
    rows.append(dict(event_type="FOMC rate decision", publisher="Federal Reserve", local_date=d.date().isoformat(), local_time=hhmm,
                     tz="America/New_York", time_basis="release time stated on the statement" if tm else "no time stated on the statement ('For immediate release')",
                     source=url))

# ---- ECB: monetary policy decisions ----
for y in range(2006, 2027):
    lst = RAW / "ecb" / f"list{y}.html"
    if not lst.exists():
        continue
    s = lst.read_text(encoding="utf-8", errors="replace")
    for iso_d, href in re.findall(r'<dt isoDate="(\d{4}-\d{2}-\d{2})">.*?<a href="(/press/pr/date/\d{4}/html/[^"]+\.en\.html)"', s, re.S):
        f = RAW / "ecb" / Path(href).name
        t = text(f) if f.exists() else ""
        tm = re.search(r"starting at (\d{1,2})[:.](\d{2}) ?(a\.m\.|p\.m\.)? ?\(?(CET|CEST)?", t)
        hhmm = ""
        if tm:
            h = int(tm.group(1)) + (12 if tm.group(3) == "p.m." and int(tm.group(1)) != 12 else 0)
            hhmm = f"{h:02d}:{tm.group(2)}"
        rows.append(dict(event_type="ECB rate decision (press conference)", publisher="ECB", local_date=iso_d, local_time=hhmm,
                         tz="Europe/Berlin", time_basis="press conference start stated in the release" if tm else "time not found in the release",
                         source=f"https://www.ecb.europa.eu{href}"))

ev = pd.DataFrame(rows)
ok = ev.local_time != ""
loc = pd.to_datetime(ev.local_date[ok] + " " + ev.local_time[ok])
ev["release_utc"] = pd.NaT
for tz, idx in ev[ok].groupby("tz").groups.items():
    ev.loc[idx, "release_utc"] = loc[idx].dt.tz_localize(tz).dt.tz_convert("UTC").dt.strftime("%Y-%m-%d %H:%M")
OUT.parent.mkdir(parents=True, exist_ok=True)
ev.to_csv(OUT, index=False)
print(f"written {OUT.relative_to(ROOT)}: {len(ev)} rows")
print(ev.groupby("event_type").agg(rows=("local_date", "size"), first=("local_date", "min"), last=("local_date", "max"),
                                   no_time=("local_time", lambda x: (x == "").sum())).to_string())
sys.exit(0)
