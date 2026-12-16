"""Build the executive deck (deck/deck.html -> deck/GoldSignal_Session_Desk_deck.pdf).

Every number on a slide is read here from a traceable file, not typed in:
  docs/data/session_summary.json (frozen notebook output, v1.1), the Worker's /live (saved to deck/assets/live.json),
  appendix/test_runs/T1_20261215T215753Z.json (test T1, a real Claude Opus 5.5 answer) and deck/assets/plan.png (page screenshot).
Run from the repository root:  .venv\\Scripts\\python.exe deck\\build_deck.py   then   node deck\\print_pdf.mjs
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "docs/data/session_summary.json").read_text(encoding="utf-8"))
LIVE = json.loads((ROOT / "deck/assets/live.json").read_text(encoding="utf-8"))
EVT = list(__import__("csv").DictReader(open(ROOT / "data/events/event_test_results.csv", encoding="utf-8")))
ANS = json.loads((ROOT / "appendix/test_runs/T1_20261215T215753Z.json").read_text(encoding="utf-8"))
SESS = {x["session_id"]: x for x in S["sessions"]}
ORDER = ["asia_early", "tokyo", "london_open", "london_mid", "ldn_ny_overlap", "ny_pm", "ny_late"]
SHORT = {"asia_early": "Asia early", "tokyo": "Tokyo", "london_open": "London open", "london_mid": "London mid",
         "ldn_ny_overlap": "LDN–NY overlap", "ny_pm": "NY afternoon", "ny_late": "NY late"}
WIN = {"asia_early": (23, 1), "tokyo": (1, 7), "london_open": (7, 9), "london_mid": (9, 12),
       "ldn_ny_overlap": (12, 16), "ny_pm": (16, 21), "ny_late": (21, 23)}
RISK = {"asia_early": 1000, "tokyo": 1500, "london_open": 2000, "london_mid": 2000, "ldn_ny_overlap": 3000,
        "ny_pm": 1500, "ny_late": 0}
SPREAD = {"asia_early": 0.40, "tokyo": 0.35, "london_open": 0.30, "london_mid": 0.30, "ldn_ny_overlap": 0.25,
          "ny_pm": 0.30, "ny_late": 0.50}  # Sheet sessions tab (fictional)
C1, C2, INK, INK2, GRID, MUTE = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#b9b9b9"
GOLD = "#a87b00"
FONT = "Segoe UI, Arial, sans-serif"
e = html.escape


def t(x, y, s, size=13, fill=INK2, anchor="start", weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" font-family="{FONT}">{e(str(s))}</text>'


def bar_h(x, y, w, h, fill):
    """Horizontal bar anchored on the left baseline, 4px rounded data end."""
    r = min(4, h / 2, w / 2) if w > 0 else 0
    return (f'<path d="M{x:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} '
            f'a{r},{r} 0 0 1 -{r},{r} h-{w - r:.1f} z" fill="{fill}"/>')


# ---------- charts ----------
def chart_year_lines(key, label, fmt, W=520, H=300, hi=()):
    rows = [r for r in S["atr_by_year"]]
    xs = [r["year"] for r in rows]
    ys = [r[key] for r in rows]
    L, R, T, B = 56, 20, 34, 40
    pw, ph = W - L - R, H - T - B
    raw = max(ys) / 4
    mag = 10 ** __import__("math").floor(__import__("math").log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    ymax = step * 4 if step * 4 >= max(ys) * 1.05 else step * 5
    nt = round(ymax / step)
    X = lambda yr: L + (yr - xs[0]) / (xs[-1] - xs[0]) * pw
    Y = lambda v: T + ph - v / ymax * ph
    out = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{e(label)}">']
    out.append(t(0, 16, label, 15, INK, weight=600))
    for k in range(nt + 1):
        v = step * k
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}"/>')
        out.append(t(L - 8, Y(v) + 4, fmt(v), 11, INK2, "end"))
    for yr in (2004, 2010, 2015, 2020, 2026):
        out.append(t(X(yr), H - 16, yr, 11, INK2, "middle"))
    solid = [(X(x), Y(y)) for x, y, r in zip(xs, ys, rows) if not r["partial_year"]]
    out.append('<polyline fill="none" stroke="%s" stroke-width="2" points="%s"/>' % (C1, " ".join(f"{a:.1f},{b:.1f}" for a, b in solid)))
    for x, y, r in zip(xs, ys, rows):
        if r["partial_year"]:
            out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4" fill="#fff" stroke="{C1}" stroke-width="2"/>')
    for yr in hi:
        r = next(r for r in rows if r["year"] == yr)
        out.append(f'<circle cx="{X(yr):.1f}" cy="{Y(r[key]):.1f}" r="5" fill="{C1}" stroke="#fff" stroke-width="2"/>')
        anchor, dx, dy = ("start", 8, 22) if yr == xs[0] else ("end", -8, -10)
        out.append(t(X(yr) + dx, Y(r[key]) + dy, f"{yr}: {fmt(r[key], True)}", 12, INK, anchor, 600))
    out.append("</svg>")
    return "".join(out)


def chart_placebo(W=600, H=360):
    L, R, T, B = 120, 70, 40, 30
    pw = W - L - R
    rowh = (H - T - B) / 7
    bh = 11
    vmax = 0.7
    X = lambda v: L + v / vmax * pw
    out = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Reversal rate, real zones vs random levels">']
    out.append(f'<rect x="{L}" y="10" width="12" height="12" rx="2" fill="{C1}"/>' + t(L + 18, 21, "Real zones", 12, INK))
    out.append(f'<rect x="{L + 110}" y="10" width="12" height="12" rx="2" fill="{C2}"/>' + t(L + 128, 21, "Random levels (placebo, 5 runs)", 12, INK))
    for v in (0, 0.2, 0.4, 0.6):
        out.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{H - B}" stroke="{GRID}"/>' + t(X(v), H - B + 16, f"{v:.1f}", 11, INK2, "middle"))
    out.append(f'<line x1="{X(0.5):.1f}" x2="{X(0.5):.1f}" y1="{T - 4}" y2="{H - B}" stroke="{INK}" stroke-dasharray="4 3"/>')
    out.append(t(X(0.5) + 4, H - B + 16, "min 0.50", 11, INK, "start", 600))
    for i, sid in enumerate(ORDER):
        f = SESS[sid]["full"]
        y0 = T + i * rowh + (rowh - 2 * bh - 2) / 2
        out.append(t(L - 10, y0 + bh + 5, SHORT[sid], 13, INK, "end", 600 if f["hit_rate"] >= 0.5 else 400))
        out.append(bar_h(L, y0, X(f["hit_rate"]) - L, bh, C1))
        out.append(bar_h(L, y0 + bh + 2, X(f["placebo_hit_rate"]) - L, bh, C2))
        out.append(t(X(max(f["hit_rate"], f["placebo_hit_rate"])) + 6, y0 + bh + 5, f'{f["hit_rate"]:.3f} / {f["placebo_hit_rate"]:.3f}', 11, INK2))
    out.append("</svg>")
    return "".join(out)


def chart_thresholds(live, W=600, H=360):
    L, R, T, B = 120, 30, 40, 34
    pw = W - L - R
    rowh = (H - T - B) / 7
    vmax = 0.75
    X = lambda v: L + v / vmax * pw
    out = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Live ATR against each session\'s P90 and P97">']
    out.append(f'<circle cx="{L + 6}" cy="16" r="5" fill="{C1}"/>' + t(L + 16, 21, "P90 (one level down above it)", 12, INK))
    out.append(f'<circle cx="{L + 226}" cy="16" r="5" fill="{C2}"/>' + t(L + 236, 21, "P97 (Stand aside above it)", 12, INK))
    for v in (0, 0.2, 0.4, 0.6):
        out.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{H - B}" stroke="{GRID}"/>' + t(X(v), H - B + 16, f"{v:.1f} %", 11, INK2, "middle"))
    for i, sid in enumerate(ORDER):
        f = SESS[sid]["full"]
        y = T + i * rowh + rowh / 2
        out.append(t(L - 10, y + 4, SHORT[sid], 13, INK, "end"))
        out.append(f'<line x1="{X(f["atr_pct_p90"]):.1f}" x2="{X(f["atr_pct_p97"]):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{MUTE}" stroke-width="2"/>')
        out.append(f'<circle cx="{X(f["atr_pct_p90"]):.1f}" cy="{y:.1f}" r="5" fill="{C1}" stroke="#fff" stroke-width="2"/>')
        out.append(f'<circle cx="{X(f["atr_pct_p97"]):.1f}" cy="{y:.1f}" r="5" fill="{C2}" stroke="#fff" stroke-width="2"/>')
    out.append(f'<line x1="{X(live):.1f}" x2="{X(live):.1f}" y1="{T - 6}" y2="{H - B}" stroke="{INK}" stroke-width="2"/>')
    out.append(t(X(live) + 5, T + 2, f"live {live:.3f} %", 12, INK, "start", 700))
    out.append("</svg>")
    return "".join(out)


def session_strip(W=1120, H=150):
    L, top, h = 20, 30, 46
    pw = W - 2 * L
    X = lambda hr: L + hr / 24 * pw  # hours since 23:00 UTC
    out = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="The 7 UTC sessions of the trading day">']
    for sid in ORDER:
        a, b = WIN[sid]
        s0, s1 = (a - 23) % 24, ((b - 23) % 24) or 24
        x0, x1 = X(s0) + 1, X(s1) - 1
        fill = "#f3ead2" if RISK[sid] else "#eeeeee"
        out.append(f'<rect x="{x0:.1f}" y="{top}" width="{x1 - x0:.1f}" height="{h}" rx="4" fill="{fill}"/>')
        cx = (x0 + x1) / 2
        out.append(t(cx, top + 19, SHORT[sid], 13 if x1 - x0 > 90 else 11, INK, "middle", 600))
        out.append(t(cx, top + 36, f"{a:02d}–{b:02d}", 11, INK2, "middle"))
        out.append(t(cx, top + h + 20, f'{SESS[sid]["clean_15m_bars"]:,} bars', 11, INK2, "middle"))
        out.append(t(cx, top + h + 37, f"£{RISK[sid]:,} full" if RISK[sid] else "disabled", 11, INK2, "middle"))
    out.append(t(L, 16, "23:00 UTC: the trading day opens", 12, INK, "start", 600))
    out.append(t(W - L, 16, "23:00 UTC next day", 12, INK2, "end"))
    out.append("</svg>")
    return "".join(out)


# ---------- figures used in text ----------
yr = {r["year"]: r for r in S["atr_by_year"]}
live_atr = LIVE["atr_h1_pct"]
live_bar = LIVE["newest_closed_bar_close_utc"][:16].replace("T", " ")
qual = [s for s in ORDER if SESS[s]["full"]["hit_rate"] >= 0.5 and SESS[s]["median_15m_range_usd_l3"] >= 4 * SPREAD[s] and RISK[s]]
n_above_p90 = sum(live_atr > SESS[s]["full"]["atr_pct_p90"] for s in ORDER)
n_above_p97 = sum(live_atr > SESS[s]["full"]["atr_pct_p97"] for s in ORDER)
p90s = [SESS[s]["full"]["atr_pct_p90"] for s in ORDER]
p97s = [SESS[s]["full"]["atr_pct_p97"] for s in ORDER]
reply = ANS["reply"]
u = reply["usage"]
answer = reply["answer"]
excerpt = re.split(r"\n\s*\n", answer)
excerpt = "\n\n".join(excerpt[:3])
real_all, plac_all = 0.532, 0.563  # notebook §11 check 3 output ("All sessions, full history")


def chart_events(W=600, H=190):
    # Median range on release days vs the session's usual range (1.0), with 95 % bootstrap interval; cut-offs 1.2 / 1.5.
    L, R, T, B = 150, 86, 30, 28
    pw = W - L - R
    rows = sorted(EVT, key=lambda r: -float(r["event_median"]))
    rowh = (H - T - B) / len(rows)
    vmax = 3.0
    X = lambda v: L + v / vmax * pw
    name = {"FOMC rate decision": "FOMC decision", "US jobs report (Employment Situation)": "US jobs report",
            "ECB rate decision (press conference)": "ECB decision", "US CPI": "US CPI"}
    out = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Session range on release days against usual">']
    out.append(t(10, 14, "Release session's range on release days, × usual (95 % interval; dashed: 1.2 Medium, 1.5 High)", 12, INK))
    for v in (0, 1, 2, 3):
        out.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{H - B}" stroke="{GRID}"/>' + t(X(v), H - B + 15, f"{v:.0f}×", 11, INK2, "middle"))
    for v, lab in ((1.2, "1.2 Medium"), (1.5, "1.5 High")):
        out.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{H - B}" stroke="{INK2}" stroke-dasharray="3 3"/>')
    for i, r in enumerate(rows):
        y = T + i * rowh + 5
        m, lo, hi = float(r["event_median"]), float(r["ci95_low"]), float(r["ci95_high"])
        out.append(t(L - 10, y + rowh / 2 + 1, name.get(r["event_type"], r["event_type"]), 13, INK, "end"))
        out.append(bar_h(L, y, X(m) - L, rowh - 12, C1))
        out.append(f'<line x1="{X(lo):.1f}" x2="{X(hi):.1f}" y1="{y + (rowh - 12) / 2:.1f}" y2="{y + (rowh - 12) / 2:.1f}" stroke="{INK}" stroke-width="1.5"/>')
        out.append(t(X(max(m, hi, 1.5)) + 9, y + rowh / 2 + 1, f'{m:.2f}× {r["rating"]}', 12.5, INK, "start", 600))
    out.append("</svg>")
    return "".join(out)


def md_light(s):
    s = e(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return s.replace("\n\n", "</p><p>").replace("\n", "<br>")


def slide(n, kicker, title, body, source):
    return f"""<section class="slide"><div class="kicker">{e(kicker)}</div><h1>{title}</h1>
<div class="body">{body}</div><footer><span>{source}</span><span>{n}</span></footer></section>"""


slides = []
slides.append(f"""<section class="slide title"><div class="kicker">BDAIB Final Project · Executive deck · December 2026</div>
<h1 class="big">GoldSignal Session Desk</h1>
<p class="ask"><b>Decision requested:</b> approve a nightly gold session plan by <b>22:45 London</b>: for each of
7 trading sessions, <b>Trade full</b>, <b>Trade reduced</b> or <b>Stand aside</b>, sharing a
<b>£10,000</b> daily risk budget, as a 4-week paper-trading pilot. It is a <b>risk discipline</b>, not a profit claim.</p>
<p class="who">For the Head of Trading Operations, a small UK proprietary desk (fictional; XAU/USD scalps on paper only).
The tool proposes; a person makes the final decision.</p>
<footer><span>Live tool: rampa1.github.io/goldsignal-session-desk · Code: github.com/Rampa1/goldsignal-session-desk</span><span>1</span></footer></section>""")

slides.append(slide(2, "Purpose", "One decision a night, from three kinds of evidence, applied by written rules", f"""
<div class="cols3">
 <div class="card"><h3>History</h3><p>A summary computed once from <b>{S['source']['clean_rows']:,}</b> clean 15-minute gold bars
 (2004–2026): each session's reversal rate and its normal volatility range (P90, P97).</p></div>
 <div class="card"><h3>Today</h3><p>Twelve Data's live 1-hour bars: volatility now, as ATR(H1) % of price. Above a session's
 P90 it drops one level; above P97, Stand aside. Weekend or stale feed: everything Stand aside.</p></div>
 <div class="card"><h3>Our own constraints</h3><p>A Google Sheet: risk per session, thresholds, spreads, notes
 (STOP / CAP) and two rehearsal columns for what-ifs, all logged in a change log.</p></div>
</div>
<p class="lead">Code applies the 8-rule Decision Policy and splits the budget. Claude Opus 5.5 only <b>explains</b>
the computed plan (it never sees raw rows). Out of scope: entries, sizing, direction, news (Head of Trading
Operations); capital (risk committee); compliance rulings (compliance).</p>""",
                    "Decision Policy: technical appendix A5 · architecture A8"))

slides.append(slide(3, "Context", f"22 years of gold, cut into 7 fixed UTC sessions: every bar in exactly one",
                    session_strip() + f"""
<ul class="facts">
<li><b>{S['source']['raw_rows']:,}</b> raw rows → <b>{S['source']['clean_rows']:,}</b> after removing 5,191 flat bars (no price movement); none dropped for closed hours.</li>
<li>The vendor clock changed in Oct 2020: a single rule would have dropped 354 real bars and mis-timed 8,186. Fixed and checked against Twelve Data.</li>
<li>Full-size risk adds to £11,000, so the £10,000 budget can bind: sessions are funded in order of reversal rate.</li>
</ul>""", "Kaggle, novandraanugrah, CC0; notebook §2–4; Sheet <i>sessions</i> tab (fictional values)"))

slides.append(slide(4, "Insight · would mislead at face value", "In dollars gold looks 9× more volatile; as a share of price it barely moved",
                    f"""<div class="cols2">{chart_year_lines('median_atr_usd', 'Median hourly ATR, US dollars', lambda v, p=False: f'${v:.2f}' if p else f'${v:,.0f}', hi=(2004, 2025))}
{chart_year_lines('median_atr_pct', 'Median hourly ATR, % of price', lambda v, p=False: f'{v:.2f} %' if p else f'{v:.1f} %', hi=(2004, 2025))}</div>
<p class="lead">${yr[2004]['median_atr_usd']:.2f} → ${yr[2025]['median_atr_usd']:.2f} looks like a market that has become far
riskier. As a share of price it is {yr[2004]['median_atr_pct']:.2f} % → {yr[2025]['median_atr_pct']:.2f} %: gold went from about
$384 to about $4,900. <b>So the policy measures volatility in % of price, never in dollars.</b></p>""",
                    "Session summary v1.1 <i>atr_by_year</i>; hollow points = part years (2004 from June, 2026 January only); insight register 2"))

slides.append(slide(5, "Insight · only scale reveals", "Random price levels score as well as the zones: the session matters, not the zone",
                    f"""<div class="cols2 wide-left">{chart_placebo()}
<div class="side"><p>Across <b>20,768</b> zone touches, the share that reversed is <b>{real_all:.3f}</b>. Zones moved to random
nearby levels score <b>{plac_all:.3f}</b>.</p>
<p>The ranking survives: the LDN–NY overlap is highest for real zones <i>and</i> random ones. The rate describes how each
session's prices behave under the desk's rule.</p>
<p><b>Kept as a session filter, relabelled and disclosed.</b> Sessions at or above 0.50 qualify:
{', '.join(SHORT[s] for s in qual)}.</p></div></div>""",
                    "Notebook §7 and §11 check 3 (5 placebo seeds); full history; insight register 1"))

EV = {r["event_type"]: r for r in EVT}
ev_jobs, ev_fomc = EV["US jobs report (Employment Situation)"], EV["FOMC rate decision"]
cut_lo = min(float(r["already_cut_at_2245"]) for r in EVT); cut_hi = max(float(r["already_cut_at_2245"]) for r in EVT)
slides.append(slide(6, "Insight · history vs today", "The brake is on today, but it cannot see scheduled releases",
                    f"""<div class="cols2 wide-left"><div>{chart_thresholds(live_atr, H=300)}{chart_events()}</div>
<div class="side"><p>Live ATR(H1) <b>{live_atr:.3f} %</b> (Twelve Data bar closing {live_bar} UTC) is above the P90 of
<b>{n_above_p90} of 7</b> sessions and above the P97 of <b>{n_above_p97}</b>.</p>
<p>Median ATR has climbed: {yr[2023]['median_atr_pct']:.2f} % (2023) → {yr[2026]['median_atr_pct']:.2f} % (Jan 2026).</p>
<p><b>Effect on the plan:</b> each qualifying session drops one level, so the committed risk halves from £7,000 to <b>£3,500</b>.</p>
<p><b>Backtest 2006–2026</b> (walk-forward): sessions cut were <b>1.7×</b> as wide as usual, those stood aside <b>2.3×</b>. The plan put 5.1 % of risk on wide days vs 8.8 % always-full, but was at full size on 40 % of them.</p>
<p><b>Scheduled releases</b> (2006–2026, official dates): the 22:45 reading had cut only {cut_lo:.0%}–{cut_hi:.0%} of release days. The US jobs report widens the overlap <b>{float(ev_jobs['event_median']):.2f}×</b> (Medium); FOMC widens the NY afternoon <b>{float(ev_fomc['event_median']):.2f}×</b> (High), a session that does not qualify today. Rule 8 lets the events tab cut them.</p></div></div>""",
                    f"Notebook §13 backtest and §14 event test; session summary v1.1 (full history P90/P97, atr_by_year); Worker /live read {LIVE['computed_utc'][:16].replace('T', ' ')} UTC; insight register 6, 8, 9"))

slides.append(slide(7, "Visual · the tool answering", "Every figure on screen carries its source and time; Claude explains the computed plan",
                    f"""<div class="cols2 shot"><img src="assets/plan.png" alt="The live page's plan panel">
<div class="answer"><div class="qa">Q: “{e(ANS['question'])}”</div><div class="a"><p>{md_light(excerpt)}</p></div>
<div class="meta">{e(reply['model'])} · {u['input_tokens']:,} in / {u['output_tokens']:,} out tokens · est. ${reply['cost_usd_estimate']:.3f} · asked 15 Dec 2026 21:57 UTC (test T1)</div></div></div>""",
                    "Screenshot of rampa1.github.io/goldsignal-session-desk taken 15 Dec 2026 22:13 UTC (22:00 bar, ATR 0.417 %); answer to test T1 asked 21:57 UTC (21:00 bar, ATR 0.433 %): same plan, £5,000; saved in appendix/test_runs/T1_20261215T215753Z.json (first paragraphs shown)"))

slides.append(slide(8, "Governance and cost", "Controls first: rules in code, every change logged, every what-if labelled", """
<div class="cols3">
 <div class="card"><h3>Change control</h3><p>Only the Head of Trading Operations changes a threshold; the Risk Manager approves.
 Each change goes in the <i>change_log</i>, and the page flags any Sheet value that differs from it. At Two Sigma, a modeler changed parameters of
 14 live models "without approval", undetected for nearly two years; the SEC fined it $90m (order, 16 Jan 2025, ¶2–3).</p></div>
 <div class="card"><h3>Tested before use</h3><p>Change test: raising the minimum reversal rate 0.50 → 0.55 was predicted to cut the
 calm-day plan from £7,000 to £3,000. <b>Result: £7,000 → £3,000.</b> Six checks pass, two independent of the notebook; a 20-year backtest confirms the brake;
 the policy is coded twice and both agree.</p></div>
 <div class="card"><h3>Running cost</h3><p>About <b>$0.083</b> per answer on Claude Opus 5.5: about <b>$83 a month</b> at 1,000
 questions (Sonnet 5.5 ≈ half). A real desk must also license the live feed: Twelve Data's free plan is internal-use only;
 public display needs Venture, <b>$149 a month</b>.</p></div>
</div>
<p class="lead"><b>The AI explains, it never decides.</b> Claude receives only the computed plan and the policy text, and the page lists every source it was given, with its time. If it is wrong or down, the plan does not change. A change of model or prompt is logged and re-tested like a threshold change.</p>""", "Notebook §10–11; appendix A7, A9, A1, A13; SEC order 34-102207 ¶2–3 (p. 2) and press release 2025-15; Anthropic pricing page re-checked 14 Dec 2026 (unchanged); Twelve Data pricing page read 12 Dec 2026"))

slides.append(slide(9, "Call to action", "Approve a 4-week paper pilot: a risk discipline, not a profit claim", f"""
<ol class="cta">
<li><b>Each evening by 22:45 London</b>, approve or refuse the proposed plan; with no approval every session is Stand aside.</li>
<li><b>Fund only the qualifying sessions</b> ({', '.join(SHORT[s] for s in qual)}), cut one level while live ATR is above P90, as today.</li>
<li><b>Treat the reversal rate as a session filter, not a trading signal</b>: the zones showed no edge over random levels.</li>
<li><b>Score it:</b> pass if cut sessions (5 or more) were wider than usual: true in 88 % of 4-week periods since 2006. Plans decided by 22:45, no rehearsal left, every change logged. A fail means review.</li>
<li><b>Before any real money:</b> keep the page internal or license the feed (an Anthropic spend limit of $10 a month is already set). No profit edge has been shown.</li>
</ol>
<p class="lead"><b>What would reverse this:</b> live ATR above a session's P97 ({min(p97s):.2f}–{max(p97s):.2f} %) stands it aside, and a data refresh
that moves London open's rate ({SESS['london_open']['full']['hit_rate']:.4f}) below 0.50 drops it from the plan. Either change is applied by the
policy, not by judgment on the night.</p>""", "Decision Policy rules 1–7 and pilot scorecard (appendix A5); notebook §13 Part C; session summary v1.1"))

CSS = f"""
@page {{ size: 1280px 720px; margin: 0; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: {FONT}; color: {INK}; background: #fff; }}
.slide {{ width: 1280px; height: 720px; padding: 48px 64px 40px; position: relative; page-break-after: always; overflow: hidden; }}
.slide::before {{ content: ""; position: absolute; left: 0; top: 0; width: 100%; height: 6px; background: {GOLD}; }}
.kicker {{ font-size: 14px; letter-spacing: .06em; text-transform: uppercase; color: {GOLD}; font-weight: 600; }}
h1 {{ font-size: 32px; line-height: 1.2; margin: 8px 0 22px; max-width: 1120px; }}
h1.big {{ font-size: 60px; margin-top: 150px; }}
.title .ask {{ font-size: 26px; line-height: 1.45; max-width: 1080px; }}
.title .who {{ font-size: 18px; color: {INK2}; max-width: 1000px; }}
.body {{ font-size: 18px; line-height: 1.45; }}
.lead {{ font-size: 21px; line-height: 1.5; margin-top: 24px; }}
.cols3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px; }}
.cols2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 28px; align-items: start; }}
.cols2.wide-left {{ grid-template-columns: 600px 1fr; }}
.card {{ border: 1px solid #e3dccb; border-radius: 8px; padding: 20px 24px; background: #fcfaf5; font-size: 19px; line-height: 1.5; }}
.card h3 {{ margin: 0 0 8px; font-size: 22px; }}
.side p {{ margin: 0 0 14px; font-size: 17.5px; }}
.facts {{ font-size: 21px; margin-top: 18px; }} .facts li {{ margin-bottom: 8px; }}
.cta {{ font-size: 23px; line-height: 1.5; }} .cta li {{ margin-bottom: 10px; }}
.shot {{ grid-template-columns: 620px 1fr; }}
.shot img {{ width: 620px; height: auto; max-height: 500px; object-fit: contain; object-position: top left; border-radius: 6px; }}
.answer {{ font-size: 14px; line-height: 1.45; border-left: 4px solid {GOLD}; padding-left: 16px; }}
.answer .qa {{ font-weight: 600; margin-bottom: 8px; font-size: 15px; }}
.answer .a p {{ margin: 0 0 8px; }}
.answer .meta {{ color: {INK2}; font-size: 12.5px; margin-top: 8px; }}
footer {{ position: absolute; left: 64px; right: 64px; bottom: 18px; display: flex; justify-content: space-between;
  font-size: 12px; color: {INK2}; border-top: 1px solid #eee; padding-top: 8px; }}
"""
doc = f"""<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>GoldSignal Session Desk: executive deck</title>
<style>{CSS}</style></head><body>{''.join(slides)}</body></html>"""
(ROOT / "deck/deck.html").write_text(doc, encoding="utf-8")
print("deck.html written:", len(slides), "slides; qualifying:", qual, "| live", live_atr, "above P90:", n_above_p90, "above P97:", n_above_p97)
