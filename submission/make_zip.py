"""Make the code .zip for the submission (no personal data, no keys):

    .venv\\Scripts\\python.exe submission\\make_zip.py

Takes only files committed to git (so worker/.dev.vars, data/raw/ and reference/ can never be included), from HEAD:
the notebook with its saved outputs, the stored summary (JSON and CSV), the page (docs/index.html and its files),
the Worker (key-free), the Sheet templates, the independent checks, and README.md, which says how to download the
Kaggle data and rerun everything. Writes submission/out/GoldSignal_Session_Desk_code.zip (git-ignored), then scans
it for anything key-like.
"""
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission" / "out" / "GoldSignal_Session_Desk_code.zip"
PATHS = ["README.md", "notebook", "docs", "worker", "sheet", "appendix/checks"]
KEYLIKE = re.compile(rb"sk-ant-[A-Za-z0-9_-]{10,}|(?i:api[_-]?key)\s*[=:]\s*['\"]?[A-Za-z0-9]{16,}")


def main():
    if subprocess.run(["git", "status", "--porcelain", "--", *PATHS], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        sys.exit("Uncommitted changes in the zipped folders: commit first, so the zip matches GitHub.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "archive", "--format=zip", "--prefix=goldsignal-session-desk/", "-o", str(OUT), "HEAD", *PATHS],
                   cwd=ROOT, check=True)
    with zipfile.ZipFile(OUT) as z:
        names = z.namelist()
        hits = [n for n in names if not n.endswith("/") and KEYLIKE.search(z.read(n))]
        bad = [n for n in names if re.search(r"\.dev\.vars|\.env|data/raw/|reference/", n)]
        must = ["goldsignal-session-desk/notebook/analysis.ipynb", "goldsignal-session-desk/docs/index.html",
                "goldsignal-session-desk/docs/data/session_summary.json", "goldsignal-session-desk/docs/data/session_summary.csv",
                "goldsignal-session-desk/worker/src/index.js", "goldsignal-session-desk/README.md"]
        missing = [m for m in must if m not in names]
    files = [n for n in names if not n.endswith("/")]
    print(f"Written: {OUT} ({OUT.stat().st_size:,} bytes, {len(files)} files)")
    print(f"key-like strings: {hits or 'none'}; secret or raw-data paths: {bad or 'none'}; required files missing: {missing or 'none'}")
    if hits or bad or missing:
        OUT.unlink()
        sys.exit("Zip removed: fix the problem above first.")


if __name__ == "__main__":
    main()
