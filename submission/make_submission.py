"""Make the single submission PDF. Run it yourself, in your own PowerShell window, from the repository folder:

    .venv\\Scripts\\python.exe submission\\make_submission.py

It asks for your name, your student number and the path to your reflection PDF. They are used only to make the
cover page and to add the reflection. Nothing you type is saved, logged or written into the repository: the cover is
made in a temporary folder that is deleted at the end, and the finished PDF goes to submission\\out\\ (git-ignored).

Order (from the brief, with a glossary page after the cover): cover -> glossary -> deck -> technical appendix -> memo -> handover note -> reflection.
Run submission\\build_parts.py first if submission\\parts\\ is missing or out of date.
"""
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "submission" / "parts"
OUT = ROOT / "submission" / "out" / "GoldSignal_Session_Desk_submission.pdf"
COVER_JSON = ROOT / "reference" / "cover_details.json"  # links only, no personal data
PART_FILES = [("Glossary of abbreviations", "0_glossary.pdf"), ("Presentation deck", "1_deck.pdf"), ("Technical appendix", "2_technical_appendix.pdf"),
              ("Memo", "3_memo.pdf"), ("Handover note", "4_handover_note.pdf")]


def find_edge():
    for p in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]:
        if Path(p).exists():
            return p
    sys.exit("Microsoft Edge not found.")


def ask(prompt):
    v = input(prompt).strip()
    if not v:
        sys.exit("Nothing entered; stopped. Nothing was saved.")
    return v


def cover_html(name, number, links, contents):
    e = lambda s: html.escape(s, quote=True)
    sheet_rows = "".join(f'<tr><td>Google Sheet: {e(k)} tab</td><td><a href="{e(v)}">{e(v)}</a></td></tr>'
                         for k, v in links["sheet_links"].items())
    toc = "".join(f"<tr><td>{e(t)}</td><td class='n'>{p}</td></tr>" for t, p in contents)
    return f"""<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>Cover</title><style>
@page {{ size: A4; margin: 22mm 20mm; }}
body {{ font-family: "Segoe UI", Arial, sans-serif; color: #1d2433; font-size: 10.5pt; }}
h1 {{ font-size: 26pt; margin: 30mm 0 4pt; }} .sub {{ font-size: 13pt; color: #6b4e00; margin: 0 0 14mm; }}
.bar {{ height: 4px; background: #b58500; margin: 0 0 10mm; }}
table {{ border-collapse: collapse; width: 100%; margin: 0 0 9mm; }}
td {{ padding: 4pt 6pt; border-bottom: 1px solid #e3dccb; vertical-align: top; }}
td:first-child {{ width: 42%; color: #555; }} td.n {{ text-align: right; width: 15%; }}
a {{ color: #1a5fb4; word-break: break-all; }} h2 {{ font-size: 12pt; color: #6b4e00; margin: 0 0 3pt; }}
.note {{ font-size: 9pt; color: #555; }}
</style></head><body>
<h1>GoldSignal Session Desk</h1>
<p class="sub">BDAIB Final Project · a decision-support tool for the Head of Trading Operations</p>
<div class="bar"></div>
<table>
<tr><td>Name</td><td><b>{e(name)}</b></td></tr>
<tr><td>Student number</td><td><b>{e(number)}</b></td></tr>
<tr><td>Live tool (GitHub Pages)</td><td><a href="{e(links['github_io'])}">{e(links['github_io'])}</a></td></tr>
{sheet_rows}
<tr><td>AI provider</td><td>{e(links['ai_provider'])}</td></tr>
<tr><td>Date</td><td>{date.today().strftime('%d %B %Y')}</td></tr>
</table>
<h2>Contents</h2>
<table>{toc}</table>
<p class="note">The desk, its budget, spreads and roles are fictional, and trading is on paper only. Prices and history
are real (Twelve Data, Kaggle). AI can make mistakes; a person makes the final decision.</p>
</body></html>"""


def main():
    missing = [f for _, f in PART_FILES if not (PARTS / f).exists()]
    if missing:
        sys.exit(f"Missing {missing}: run .venv\\Scripts\\python.exe submission\\build_parts.py first.")
    links = json.loads(COVER_JSON.read_text(encoding="utf-8"))

    print("Your name and student number go on the cover page only and are not saved anywhere.")
    name = ask("Name: ")
    number = ask("Student number: ")
    refl = Path(ask("Path to your reflection PDF: ").strip('"').strip("'"))
    if not refl.exists() or refl.suffix.lower() != ".pdf":
        sys.exit(f"Not a PDF file: {refl}")

    words = len(re.findall(r"[A-Za-z0-9][\w'’-]*", " ".join(p.extract_text() or "" for p in PdfReader(str(refl)).pages)))
    print(f"Reflection: about {words} words (the brief asks for 300–500)."
          + ("" if 300 <= words <= 500 else "  <- outside 300–500; check before submitting."))

    # page numbers for the contents table (cover = page 1)
    counts = [(t, len(PdfReader(str(PARTS / f)).pages)) for t, f in PART_FILES]
    counts.append(("Reflection", len(PdfReader(str(refl)).pages)))
    contents, page = [], 2
    for t, n in counts:
        contents.append((t, page))
        page += n

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "cover.html").write_text(cover_html(name, number, links, contents), encoding="utf-8")
        cover_pdf = tmp / "cover.pdf"
        subprocess.run([find_edge(), "--headless=new", "--disable-gpu", f"--user-data-dir={tmp / 'edge'}",
                        "--no-pdf-header-footer", f"--print-to-pdf={cover_pdf}", (tmp / "cover.html").as_uri()],
                       check=True, capture_output=True, timeout=180)
        w = PdfWriter()
        w.append(str(cover_pdf), outline_item="Cover")
        for t, f in PART_FILES:
            w.append(str(PARTS / f), outline_item=t)
        w.append(str(refl), outline_item="Reflection")
        w.add_metadata({"/Title": "GoldSignal Session Desk: BDAIB Final Project submission"})
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with open(OUT, "wb") as fh:
            w.write(fh)
        shutil.rmtree(tmp / "edge", ignore_errors=True)
    total = len(PdfReader(str(OUT)).pages)
    print(f"Written: {OUT} ({total} pages). Contents: " + ", ".join(f"{t} p.{p}" for t, p in contents))
    print("Nothing you typed was saved. Open the PDF and check the cover before submitting.")


if __name__ == "__main__":
    main()
