// The sessions tab as created (change_log row 1, 13 Dec 2026: "created v1 (values fictional)"), = sheet/sessions.csv.
// Used by the unlogged-change check (rule 7): a policy value must equal its last logged new_value, or this value if never changed.
// A test (worker/test/policy.test.mjs) fails if this drifts from sheet/sessions.csv.
export const BASELINE_VERSION = "v1, 13 Dec 2026 (change_log set-up row)";
export const SESSIONS_BASELINE = [
  { session_id: "asia_early",     start_utc: "23:00", end_utc: "01:00", risk_full_gbp: "1000", min_hit_rate: "0.50", spread_usd: "0.40", enabled: "TRUE" },
  { session_id: "tokyo",          start_utc: "01:00", end_utc: "07:00", risk_full_gbp: "1500", min_hit_rate: "0.50", spread_usd: "0.35", enabled: "TRUE" },
  { session_id: "london_open",    start_utc: "07:00", end_utc: "09:00", risk_full_gbp: "2000", min_hit_rate: "0.50", spread_usd: "0.30", enabled: "TRUE" },
  { session_id: "london_mid",     start_utc: "09:00", end_utc: "12:00", risk_full_gbp: "2000", min_hit_rate: "0.50", spread_usd: "0.30", enabled: "TRUE" },
  { session_id: "ldn_ny_overlap", start_utc: "12:00", end_utc: "16:00", risk_full_gbp: "3000", min_hit_rate: "0.50", spread_usd: "0.25", enabled: "TRUE" },
  { session_id: "ny_pm",          start_utc: "16:00", end_utc: "21:00", risk_full_gbp: "1500", min_hit_rate: "0.50", spread_usd: "0.30", enabled: "TRUE" },
  { session_id: "ny_late",        start_utc: "21:00", end_utc: "23:00", risk_full_gbp: "0",    min_hit_rate: "0.50", spread_usd: "0.50", enabled: "FALSE" },
];
