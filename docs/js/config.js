// Public addresses only: no key ever goes in this file (hard rule 2).
export const CONFIG = {
  // Cloudflare Worker (holds the Twelve Data and Anthropic keys as secrets)
  WORKER_URL: "https://goldsignal-session-desk.jeynah.workers.dev",
  // Google Sheet, File > Share > Publish to web > CSV, one link per tab
  SHEET_SESSIONS_CSV: "",
  SHEET_CHANGELOG_CSV: "",
  // Frozen notebook output, served from this site
  SUMMARY_URL: "data/session_summary.json",
};
