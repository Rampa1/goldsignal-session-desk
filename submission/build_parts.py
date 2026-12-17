"""Build the public parts of the submission PDF (no personal data): the technical appendix and the handover note.

    .venv\\Scripts\\python.exe submission\\build_parts.py

Writes submission/parts/2_technical_appendix.pdf and submission/parts/4_handover_note.pdf, and copies the deck and
memo PDFs in as 1_deck.pdf and 3_memo.pdf. The cover page and the reflection are added only by make_submission.py,
which the student runs; neither is ever written into the repository.

The appendix resolves its include markers:
  <!-- include: insight_register.md -->                     the whole file
  <!-- include: test_log.md from "## The eight tests" -->   from that heading to the end
Included headings are moved down two levels so they sit under the appendix section.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import mistune
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "appendix"
PARTS = ROOT / "submission" / "parts"


def find_edge():
    for p in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]:
        if Path(p).exists():
            return p
    sys.exit("Microsoft Edge not found.")


def print_pdf(html_path: Path, pdf_path: Path):
    """Print an HTML file to PDF with headless Edge (no header or footer added by the browser)."""
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([find_edge(), "--headless=new", "--disable-gpu", f"--user-data-dir={prof}",
                        "--no-pdf-header-footer", f"--print-to-pdf={pdf_path}", html_path.as_uri()],
                       check=True, capture_output=True, timeout=180)
    if not pdf_path.exists():
        sys.exit(f"Edge did not write {pdf_path}")


def demote(md: str, levels: int = 2) -> str:
    return re.sub(r"^(#{1,4}) ", lambda m: "#" * min(6, len(m.group(1)) + levels) + " ", md, flags=re.M)


def resolve_includes(md: str) -> str:
    def repl(m):
        name, start = m.group(1).strip(), m.group(3)
        text = (APP / name).read_text(encoding="utf-8")
        if start:
            i = text.find(start)
            if i < 0:
                sys.exit(f"include: heading {start!r} not found in {name}")
            text = text[i:]
        else:
            text = re.sub(r"\A# .*\n", "", text)  # drop the file's own title; the appendix heading names it
        return demote(text)
    return re.sub(r'<!-- include: (\S+)( from "([^"]+)")? -->', repl, md)


CSS = """
@page { size: A4; margin: 16mm 15mm 16mm 15mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 9.6pt; line-height: 1.42; color: #1d2433; }
h1 { font-size: 19pt; margin: 0 0 6pt; border-bottom: 3px solid #b58500; padding-bottom: 4pt; }
h2 { font-size: 14pt; color: #6b4e00; margin: 0 0 6pt; break-before: page; }
h1 + p + p + table + p + hr + h2, .first-h2 { break-before: auto; }
h3 { font-size: 11.2pt; color: #6b4e00; margin: 12pt 0 4pt; }
h4 { font-size: 10.2pt; margin: 10pt 0 3pt; }
h5, h6 { font-size: 9.8pt; margin: 8pt 0 3pt; }
p { margin: 0 0 6pt; }
ul, ol { margin: 0 0 6pt; padding-left: 16pt; }
li { margin: 1pt 0; }
code { font-family: Consolas, monospace; font-size: 8.6pt; background: #f3f1ea; padding: 0 2px; border-radius: 2px; overflow-wrap: anywhere; }
pre { font-size: 8pt; background: #f3f1ea; padding: 6pt; white-space: pre-wrap; overflow-wrap: anywhere; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 8pt; font-size: 8.2pt; line-height: 1.3; }
th, td { border: 1px solid #d5d0c2; padding: 3pt 4pt; vertical-align: top; text-align: left; overflow-wrap: break-word; }
th { background: #f6f1e2; }
.legend { font-size: 8.4pt; line-height: 1.7; margin: 2pt 0 8pt; }
.sw { display: inline-block; width: 11pt; height: 8pt; border: 1.5px solid; border-radius: 2px; vertical-align: -1pt; margin: 0 3pt 0 8pt; }
tr { break-inside: avoid; }
hr { border: 0; border-top: 1px solid #ddd; margin: 8pt 0; }
img { max-width: 100%; }
a { color: #1a5fb4; overflow-wrap: anywhere; }
.policy-detail { break-before: page; }
.page-figure { break-before: page; } .page-figure img { max-height: 232mm; display: block; margin: 0 auto; }
"""


def md_to_html(md: str, title: str, extra_css: str = "") -> str:
    render = mistune.create_markdown(plugins=["table", "strikethrough"], escape=False)
    body = render(md)
    return (f'<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>{title}</title>'
            f"<style>{CSS}{extra_css}</style></head><body>{body}</body></html>")


def pdf_text_pages(pdf: Path):
    return [p.extract_text() or "" for p in PdfReader(str(pdf)).pages]


def main():
    PARTS.mkdir(parents=True, exist_ok=True)

    # 1 and 3: deck and memo, as already built
    shutil.copyfile(ROOT / "deck" / "GoldSignal_Session_Desk_deck.pdf", PARTS / "1_deck.pdf")
    shutil.copyfile(ROOT / "memo" / "GoldSignal_memo.pdf", PARTS / "3_memo.pdf")

    # 2: technical appendix
    md = resolve_includes((APP / "technical_appendix.md").read_text(encoding="utf-8"))
    md = md.replace("### Policy detail, as coded", '<div class="policy-detail"></div>\n\n### Policy detail, as coded', 1)
    html = md_to_html(md, "GoldSignal Session Desk: technical appendix")
    html = html.replace("<h2", '<h2 class="first-h2"', 1)  # A1 follows the contents line, no blank page
    tmp = APP / "_appendix_print.html"  # beside the markdown so assets/architecture.png resolves
    tmp.write_text(html, encoding="utf-8")
    out = PARTS / "2_technical_appendix.pdf"
    try:
        print_pdf(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
    pages = pdf_text_pages(out)
    a5 = next(i for i, t in enumerate(pages) if "A5. Decision Policy" in t)
    detail = next(i for i, t in enumerate(pages) if "Policy detail, as coded" in t)
    print(f"technical appendix: {len(pages)} pages; one-page Decision Policy = page {a5 + 1}, "
          f"detail starts page {detail + 1} -> policy fits one page: {detail - a5 == 1}")
    if "include:" in "".join(pages):
        sys.exit("an include marker was not resolved")

    # 0: glossary of abbreviations (one page, placed after the cover)
    html = md_to_html((APP / "glossary.md").read_text(encoding="utf-8"), "Glossary of abbreviations",
                      "@page { margin: 12mm 14mm; } body { font-size: 8.6pt; line-height: 1.3; } td, th { padding: 1.6pt 5pt; }")
    tmp = APP / "_glossary_print.html"
    tmp.write_text(html, encoding="utf-8")
    out = PARTS / "0_glossary.pdf"
    try:
        print_pdf(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
    n = len(PdfReader(str(out)).pages)
    print(f"glossary: {n} page(s) -> one page: {n == 1}")

    # 4: handover note (must be one page)
    html = md_to_html((APP / "handover_note.md").read_text(encoding="utf-8"), "Handover note",
                      "@page { margin: 12mm 14mm; } body { font-size: 9.2pt; line-height: 1.36; }")
    tmp = APP / "_handover_print.html"
    tmp.write_text(html, encoding="utf-8")
    out = PARTS / "4_handover_note.pdf"
    try:
        print_pdf(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
    n = len(PdfReader(str(out)).pages)
    print(f"handover note: {n} page(s) -> one page: {n == 1}")
    for f in sorted(PARTS.glob("*.pdf")):
        print(f"  {f.name}: {len(PdfReader(str(f)).pages)} pages")


if __name__ == "__main__":
    main()
