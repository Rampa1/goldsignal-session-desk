// Live feed: bar cleaning and ATR(H1) %, the same rules as notebook/analysis.ipynb (sections 3 and 5).
// Pure functions, no network: tested with `node worker/test/market.test.mjs`.
import { nyClosed, nyParts, marketState, openMinutesBetween } from "../../docs/js/clock.js";
export { nyClosed, nyParts, marketState, openMinutesBetween };

// Twelve Data time_series rows, timezone=UTC: {datetime: "YYYY-MM-DD HH:MM:SS", open, high, low, close} as strings.
export function parseBars(values) {
  return values
    .map((v) => ({
      t: Date.parse(v.datetime.replace(" ", "T") + "Z"),
      o: Number(v.open), h: Number(v.high), l: Number(v.low), c: Number(v.close),
    }))
    .sort((a, b) => a.t - b.t);
}

// Keep closed H1 bars in open market hours that are not flat: the notebook's cleaning, applied to the live feed.
export function cleanBars(bars, nowMs) {
  const log = { received: bars.length, dropped_incomplete: 0, dropped_closed_hours: 0, dropped_flat: 0 };
  const kept = [];
  for (const b of bars) {
    if (b.t + 3600e3 > nowMs) { log.dropped_incomplete++; continue; }
    if (nyClosed(new Date(b.t))) { log.dropped_closed_hours++; continue; }
    if (b.o === b.h && b.h === b.l && b.l === b.c) { log.dropped_flat++; continue; }
    kept.push(b);
  }
  log.kept = kept.length;
  return { kept, log };
}

// Wilder ATR(14) series on H1 bars (null until 14 bars); ATR% = 100 * ATR / close of the same bar.
export function wilderAtrSeries(bars, n = 14) {
  const out = [];
  let atr = null, sum = 0;
  bars.forEach((b, i) => {
    const tr = i === 0 ? b.h - b.l : Math.max(b.h - b.l, Math.abs(b.h - bars[i - 1].c), Math.abs(b.l - bars[i - 1].c));
    if (i < n) { sum += tr; if (i === n - 1) atr = sum / n; }
    else atr = (atr * (n - 1) + tr) / n;
    out.push(atr == null ? null : { bar_open_ms: b.t, atr_usd: atr, atr_pct: (100 * atr) / b.c, close: b.c });
  });
  return out;
}

export function wilderAtr(bars, n = 14) {
  const s = wilderAtrSeries(bars, n);
  const last = s[s.length - 1];
  return last ? { atr_usd: last.atr_usd, atr_pct: last.atr_pct, close: last.close, bar_open_utc: new Date(last.bar_open_ms).toISOString() } : null;
}

// Live block for the page, the policy code and the model.
// status: "ok" (open), "break" (scheduled NY daily break: plan from the newest closed bar),
//         "closed" (weekend), "stale" (newest closed bar > 120 open-market minutes old, or feed unreadable).
// atr_series: the last 72 closed bars' ATR, so a plan can be recomputed as at the 22:45 London decision.
export function buildLive({ values, quote, nowMs }) {
  const now = new Date(nowMs);
  const { kept, log } = cleanBars(parseBars(values), nowMs);
  const series = wilderAtrSeries(kept).filter(Boolean);
  const last = series[series.length - 1];
  const newestCloseMs = last ? last.bar_open_ms + 3600e3 : null;
  const ageOpenMin = last ? openMinutesBetween(newestCloseMs, nowMs) : null;
  const ms = marketState(now);
  const quoteMs = quote && quote.last_quote_at ? Number(quote.last_quote_at) * 1000 : null;

  let status = ms === "weekend" ? "closed" : ms === "break" ? "break" : "ok";
  let status_reason = ms === "weekend" ? "weekend: market closed from Friday 17:00 to Sunday 18:00 New York"
    : ms === "break" ? "scheduled daily break, 17:00–18:00 New York (the plan uses the newest closed bar)" : null;
  if (!last) { status = "stale"; status_reason = "not enough clean H1 bars to compute ATR(14)"; }
  else if (ageOpenMin > 120) { status = "stale"; status_reason = `newest closed H1 bar is ${ageOpenMin} minutes of open market old (limit 120)`; }

  return {
    source: "Twelve Data, XAU/USD 1h time series (timezone UTC) and quote",
    computed_utc: now.toISOString(),
    new_york_time: nyParts(now).label,
    status, status_reason,
    atr_h1_usd: last ? round(last.atr_usd, 4) : null,
    atr_h1_pct: last ? round(last.atr_pct, 4) : null,
    atr_bar_open_utc: last ? new Date(last.bar_open_ms).toISOString() : null,
    newest_closed_bar_close_utc: newestCloseMs ? new Date(newestCloseMs).toISOString() : null,
    newest_bar_age_open_minutes: ageOpenMin,
    bars: log,
    atr_series: series.slice(-72).map((x) => ({ close_utc: new Date(x.bar_open_ms + 3600e3).toISOString(), atr_pct: round(x.atr_pct, 4) })),
    quote: quote ? {
      price: round(Number(quote.close), 2),
      last_quote_utc: quoteMs ? new Date(quoteMs).toISOString() : null,
      age_minutes: quoteMs ? Math.round((nowMs - quoteMs) / 60000) : null,
      twelve_data_is_market_open: quote.is_market_open,
      note: "Twelve Data reports is_market_open true and keeps quoting at weekends, so the market state is decided by the New York clock instead.",
    } : null,
  };
}

function round(x, k) { const f = 10 ** k; return Math.round(x * f) / f; }
