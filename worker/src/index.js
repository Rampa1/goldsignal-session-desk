// GoldSignal Session Desk Worker.
//   GET  /health  -> liveness
//   GET  /live    -> live ATR(H1) % block from Twelve Data (60 s cache; 10 min while the market is closed)
//   POST /ask     -> {question} : reads Sheet + summary + live, sends the computed results and the policy to Claude
// Secrets (never in this repository): TWELVEDATA_API_KEY, ANTHROPIC_API_KEY  ->  npx wrangler secret put <NAME>

import Anthropic from "@anthropic-ai/sdk";
import { buildLive } from "./market.js";
import { SYSTEM_PROMPT } from "./prompt.js";
import { parseCsv } from "./csv.js";
import { buildPlans } from "../../docs/js/policy.js";

const TD = "https://api.twelvedata.com";
const MODEL = "claude-opus-5-5";
const memo = new Map(); // per-isolate cache: key -> {expires, value}

export default {
  async fetch(request, env, ctx) {
    const origin = request.headers.get("Origin") || "";
    const allowed = (env.ALLOWED_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);
    const corsOk = allowed.includes(origin);
    const headers = {
      "content-type": "application/json; charset=utf-8",
      ...(corsOk ? { "Access-Control-Allow-Origin": origin, "Vary": "Origin" } : {}),
    };
    if (request.method === "OPTIONS") {
      return new Response(null, { status: corsOk ? 204 : 403, headers: corsOk ? {
        ...headers, "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Allow-Headers": "content-type", "Access-Control-Max-Age": "86400",
      } : {} });
    }
    const url = new URL(request.url);
    const reply = (obj, status = 200) => new Response(JSON.stringify(obj, null, 2), { status, headers });
    try {
      if (url.pathname === "/health") return reply({ ok: true, time_utc: new Date().toISOString() });
      if (url.pathname === "/live" && request.method === "GET") return reply(await getLive(env));
      if (url.pathname === "/ask" && request.method === "POST") {
        // Browsers send Origin; the Anthropic call is only made for the desk's own page.
        if (!corsOk) return reply({ error: "origin not allowed" }, 403);
        return reply(await ask(request, env));
      }
      return reply({ error: "not found" }, 404);
    } catch (e) {
      return reply({ error: String(e && e.message ? e.message : e) }, 500);
    }
  },
};

async function cached(key, fn) {
  const hit = memo.get(key);
  if (hit && hit.expires > Date.now()) return { ...hit.value, cache: "hit" };
  const { value, ttl } = await fn();
  memo.set(key, { expires: Date.now() + ttl * 1000, value });
  return { ...value, cache: "miss" };
}

async function tdJson(path, params, env) {
  const q = new URLSearchParams({ ...params, apikey: env.TWELVEDATA_API_KEY });
  const r = await fetch(`${TD}/${path}?${q}`);
  const j = await r.json();
  if (j.status === "error") throw new Error(`Twelve Data ${path}: ${j.message}`);
  return j;
}

// Rule 3 input. 2 Twelve Data credits per refresh (time_series + quote); free plan 8/min, 800/day.
async function getLive(env) {
  return cached("live", async () => {
    const nowMs = Date.now();
    try {
      const [ts, quote] = await Promise.all([
        tdJson("time_series", { symbol: "XAU/USD", interval: "1h", outputsize: "500", timezone: "UTC" }, env),
        tdJson("quote", { symbol: "XAU/USD" }, env),
      ]);
      const live = buildLive({ values: ts.values || [], quote, nowMs });
      return { value: live, ttl: live.status === "closed" ? 600 : 60 };
    } catch (e) {
      // Fail safe: an unreadable feed is treated as stale (every session Stand aside).
      return { value: { source: "Twelve Data", computed_utc: new Date(nowMs).toISOString(), status: "stale",
        status_reason: `live feed error: ${e.message}`, atr_h1_pct: null, quote: null }, ttl: 30 };
    }
  });
}

// Google serves a published CSV with cache-control max-age=300, so a plain fetch can return a copy
// up to 5 minutes old (T10 run 1, 14 Dec). Ask for a fresh copy with a unique nocache parameter;
// if that request fails (a new publish link can refuse unknown parameters for a minute), fall back
// to the plain URL and say so in the source record.
async function fetchSheetCsv(url, label) {
  const sep = url.includes("?") ? "&" : "?";
  try {
    const r = await fetch(`${url}${sep}nocache=${Date.now()}`, { redirect: "follow" });
    if (r.ok) return { text: await r.text(), fetch_mode: "cache-busted" };
  } catch (_) { /* fall through to the plain URL */ }
  const r = await fetch(url, { redirect: "follow" });
  if (!r.ok) throw new Error(`${label} CSV HTTP ${r.status}`);
  return { text: await r.text(), fetch_mode: "plain URL (cache-busting request failed; copy may be up to 5 min old)" };
}

async function getSheet(env) {
  return cached("sheet", async () => {
    if (!env.SHEET_SESSIONS_CSV_URL) return { value: { error: "SHEET_SESSIONS_CSV_URL not set", rows: [] }, ttl: 30 };
    const f = await fetchSheetCsv(env.SHEET_SESSIONS_CSV_URL, "Sheet");
    const rows = parseCsv(f.text);
    return { value: { source: "Google Sheet, sessions tab (published CSV)", read_utc: new Date().toISOString(), fetch_mode: f.fetch_mode, rows }, ttl: 60 };
  });
}

// Rule 8 input. Not configured -> null (the plan says rule 8 was not applied); configured but unreadable -> {error} (fail safe).
async function getEvents(env) {
  if (!env.SHEET_EVENTS_CSV_URL) return null;
  return cached("events", async () => {
    try {
      const f = await fetchSheetCsv(env.SHEET_EVENTS_CSV_URL, "events");
      const rows = parseCsv(f.text);
      return { value: { source: "Google Sheet, events tab (published CSV)", read_utc: new Date().toISOString(), fetch_mode: f.fetch_mode, rows }, ttl: 60 };
    } catch (e) {
      return { value: { error: e.message, read_utc: new Date().toISOString() }, ttl: 30 };
    }
  });
}

// Rule 7 input (unlogged-change check). Not configured -> null; unreadable -> {error}: the check is reported as not run.
// It never changes a level: it is a warning to the person deciding.
async function getChangelog(env) {
  if (!env.SHEET_CHANGELOG_CSV_URL) return null;
  return cached("changelog", async () => {
    try {
      const f = await fetchSheetCsv(env.SHEET_CHANGELOG_CSV_URL, "change_log");
      return { value: { source: "Google Sheet, change_log tab (published CSV)", read_utc: new Date().toISOString(), fetch_mode: f.fetch_mode, rows: parseCsv(f.text) }, ttl: 60 };
    } catch (e) {
      return { value: { error: e.message, read_utc: new Date().toISOString() }, ttl: 30 };
    }
  });
}

async function getSummary(env) {
  return cached("summary", async () => {
    const r = await fetch(env.SUMMARY_URL);
    if (!r.ok) throw new Error(`summary HTTP ${r.status}`);
    const s = await r.json();
    return { value: s, ttl: 300 };
  });
}

// The summary as the model sees it: both histories per session (the policy uses summary.policy_history), plus the
// big-data context for insight questions. Computed results only, no rows.
function summaryFacts(s) {
  const pick = (x) => ({ zone_touches: x.zone_touches, hit_rate: x.hit_rate, placebo_hit_rate: x.placebo_hit_rate,
    atr_pct_p50: x.atr_pct_p50, atr_pct_p90: x.atr_pct_p90, atr_pct_p97: x.atr_pct_p97 });
  return {
    source: "docs/data/session_summary.json (frozen notebook output)",
    summary_version: s.summary_version, built_utc: s.built_utc, policy_history: s.policy_history,
    histories: s.histories, clean_rows: s.source && s.source.clean_rows,
    hit_rate_label: s.hit_rate_label, hit_rate_limit: s.hit_rate_limit,
    sessions: s.sessions.map((x) => ({
      session_id: x.session_id, clean_15m_bars: x.clean_15m_bars,
      median_15m_range_usd_last_3y: x.median_15m_range_usd_l3, median_15m_range_usd_full: x.median_15m_range_usd_full,
      full: pick(x.full), last_3y: pick(x.last_3y),
    })),
    zone_kind_hit_rate_full: s.zone_kind_hit_rate_full,
    atr_by_year: s.atr_by_year,
  };
}

async function ask(request, env) {
  const body = await request.json().catch(() => ({}));
  const question = String(body.question || "").trim();
  if (!question) return { error: "empty question" };
  if (question.length > 1000) return { error: "question longer than 1000 characters" };

  const [sheet, summary, live, events, changelog] = await Promise.all([getSheet(env), getSummary(env), getLive(env), getEvents(env), getChangelog(env)]);
  const nowMs = Date.now();
  // Rules 1-5 computed in code (docs/js/policy.js, the same module the page uses). The model only explains.
  const plan = buildPlans({ rows: sheet.rows || [], summary, live, nowMs, events, changelog });
  const { atr_series, ...liveFacts } = live; // the ATR series is used by the code, not needed by the model
  const facts = {
    asked_utc: new Date(nowMs).toISOString(),
    sheet: { source: sheet.source, read_utc: sheet.read_utc, rows: sheet.rows },
    summary: summaryFacts(summary),
    live: liveFacts,
    events: events ? (events.error ? { error: events.error } : { source: events.source, read_utc: events.read_utc, rows: events.rows }) : { note: "events tab not configured" },
    plan,
    rehearsal: plan.next_day ? plan.next_day.rehearsal.active : false,
  };

  const client = new Anthropic({ apiKey: env.ANTHROPIC_API_KEY });
  const msg = await client.beta.messages.create({
    model: MODEL,
    max_tokens: 8000,
    betas: ["server-side-fallback-2026-07-01"],
    fallbacks: "default",
    output_config: { effort: "medium" },
    system: [{ type: "text", text: SYSTEM_PROMPT, cache_control: { type: "ephemeral" } }],
    messages: [{ role: "user", content: `<computed_results>\n${JSON.stringify(facts)}\n</computed_results>\n\nQuestion: ${question}` }],
  });

  const text = msg.content.filter((b) => b.type === "text").map((b) => b.text).join("\n").trim();
  const u = msg.usage || {};
  const p = { in: Number(env.PRICE_INPUT_PER_MTOK), out: Number(env.PRICE_OUTPUT_PER_MTOK), cw: Number(env.PRICE_CACHE_WRITE_PER_MTOK), cr: Number(env.PRICE_CACHE_READ_PER_MTOK) };
  const cost = ((u.input_tokens || 0) * p.in + (u.output_tokens || 0) * p.out + (u.cache_creation_input_tokens || 0) * p.cw + (u.cache_read_input_tokens || 0) * p.cr) / 1e6;
  return {
    answer: msg.stop_reason === "refusal" ? "The model declined to answer this question." : text,
    stop_reason: msg.stop_reason,
    truncated: msg.stop_reason === "max_tokens",
    model: msg.model,
    usage: u,
    cost_usd_estimate: Math.round(cost * 1e5) / 1e5,
    price_basis: `${env.MODEL_PRICE_NOTE}`,
    facts_sent: facts,
    // Not sent to the model: how each Sheet tab was fetched (audit of the T10 cache fix).
    sheet_fetch: { sessions: sheet.fetch_mode || null, events: events?.fetch_mode || null, change_log: changelog?.fetch_mode || null },
  };
}
