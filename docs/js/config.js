// Public addresses only: no key ever goes in this file (hard rule 2).
export const CONFIG = {
  // Cloudflare Worker (holds the Twelve Data and Anthropic keys as secrets)
  WORKER_URL: "https://goldsignal-session-desk.jeynah.workers.dev",
  // Google Sheet, File > Share > Publish to web > CSV, one link per tab
  SHEET_SESSIONS_CSV: "https://docs.google.com/spreadsheets/d/e/2PACX-1vTsZ-1CebjYPSr0YpZwbn_KHDJ4PkV7hqnePJHsRhDwdef3eM08GuvZD1P0R6YjA84wiTE512RGu2DY/pub?gid=1451192424&single=true&output=csv",
  SHEET_CHANGELOG_CSV: "",
  // Frozen notebook output, served from this site
  SUMMARY_URL: "data/session_summary.json",
};
