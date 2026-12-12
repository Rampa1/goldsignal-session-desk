"""Send one test-log question to the live tool and keep the full answer.

It calls the Worker's /ask endpoint exactly as the page does (with the github.io origin), so it costs one
Claude Sonnet 5.5 answer (about 2-3 US cents). It saves the JSON reply to appendix/test_runs/<id>_<UTC time>.json and appends a
line to appendix/test_runs/questions.csv (the question count and cost for the test log).

Run from the repository root:
    py appendix/checks/ask.py T1 "What should we do today?"
"""
import csv
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASK = "https://goldsignal-session-desk.jeynah.workers.dev/ask"
ORIGIN = "https://rampa1.github.io"


def main():
    test_id, question = sys.argv[1], sys.argv[2]
    now = datetime.now(timezone.utc)
    req = urllib.request.Request(ASK, data=json.dumps({"question": question}).encode(), method="POST",
                                 headers={"content-type": "application/json", "Origin": ORIGIN,
                                          "User-Agent": "goldsignal-test-log"})
    with urllib.request.urlopen(req, timeout=240) as r:
        reply = json.loads(r.read().decode("utf-8"))
    d = ROOT / "appendix/test_runs"
    d.mkdir(exist_ok=True)
    stamp = f"{now:%Y%m%dT%H%M%S}Z"
    (d / f"{test_id}_{stamp}.json").write_text(json.dumps({"test_id": test_id, "asked_utc": now.isoformat(timespec="seconds"),
                                                           "question": question, "reply": reply}, indent=2), encoding="utf-8")
    u = reply.get("usage", {})
    log = d / "questions.csv"
    new = not log.exists()
    with open(log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["asked_utc", "test_id", "question", "model", "input_tokens", "output_tokens",
                        "cache_write_tokens", "cache_read_tokens", "cost_usd_estimate", "rehearsal"])
        w.writerow([now.isoformat(timespec="seconds"), test_id, question, reply.get("model"), u.get("input_tokens"),
                    u.get("output_tokens"), u.get("cache_creation_input_tokens"), u.get("cache_read_input_tokens"),
                    reply.get("cost_usd_estimate"), (reply.get("facts_sent") or {}).get("rehearsal")])
    print(reply.get("answer") or reply)
    print(f"--- {reply.get('model')} | in {u.get('input_tokens')} out {u.get('output_tokens')} "
          f"| est. ${reply.get('cost_usd_estimate')} | saved {test_id}_{stamp}.json")


if __name__ == "__main__":
    main()
