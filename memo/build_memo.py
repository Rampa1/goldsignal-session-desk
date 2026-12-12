"""memo/memo.md -> memo/memo.html (A4, print styles). Then: node memo/print_memo.mjs  -> memo/GoldSignal_memo.pdf
A small converter for the markdown used in the memo (headings, bold, italics, links, lists, one table)."""
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
src = (ROOT / "memo.md").read_text(encoding="utf-8").splitlines()


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\*(.+?)\*", r"<i>\1</i>", s)
    s = re.sub(r"(https?://[^\s<]+)", r'<a href="\1">\1</a>', s)
    return s


out, para, i = [], [], 0


def flush():
    if para:
        out.append("<p>" + " ".join(inline(x) for x in para) + "</p>")
        para.clear()


while i < len(src):
    line = src[i].rstrip()
    if line.startswith("# "):
        flush(); out.append(f"<h1>{inline(line[2:])}</h1>")
    elif line.startswith("## "):
        flush(); out.append(f"<h2>{inline(line[3:])}</h2>")
    elif line.startswith("|"):
        flush()
        rows = []
        while i < len(src) and src[i].startswith("|"):
            rows.append([c.strip() for c in src[i].strip().strip("|").split("|")]); i += 1
        head, body = rows[0], [r for r in rows[2:]]
        out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>" +
                   "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body) + "</table>")
        continue
    elif re.match(r"^\d+\. ", line):
        flush()
        items = []
        while i < len(src) and (re.match(r"^\d+\. ", src[i]) or src[i].startswith("   ")):
            if re.match(r"^\d+\. ", src[i]):
                items.append(re.sub(r"^\d+\. ", "", src[i]).strip())
            else:
                items[-1] += " " + src[i].strip()
            i += 1
        out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>")
        continue
    elif line.startswith("**") and i < 6:
        flush(); out.append(f'<div class="hdr">{inline(line)}</div>')
    elif not line.strip():
        flush()
    else:
        para.append(line.strip())
    i += 1
flush()

CSS = """@page { size: A4; margin: 18mm 20mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #191919; }
h1 { font-size: 20pt; margin: 0 0 8px; border-bottom: 3px solid #a87b00; padding-bottom: 6px; }
h2 { font-size: 12.5pt; margin: 14px 0 4px; color: #6b4f00; }
p { margin: 0 0 7px; } .hdr { margin: 1px 0; } .hdr + h2 { margin-top: 16px; }
table { border-collapse: collapse; width: 100%; margin: 4px 0 6px; font-size: 9.8pt; }
th, td { border: 1px solid #ddd; padding: 4px 7px; text-align: left; vertical-align: top; } th { background: #f6f1e3; }
ol { margin: 0; padding-left: 18px; font-size: 9.5pt; } a { color: #1a5fb4; word-break: break-all; }"""
(ROOT / "memo.html").write_text(f'<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>Memo: GoldSignal Session Desk</title><style>{CSS}</style></head><body>{"".join(out)}</body></html>', encoding="utf-8")
print("memo.html written")
