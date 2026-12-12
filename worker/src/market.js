// Market clock, bar cleaning and ATR(H1) %: the same rules as notebook/analysis.ipynb (sections 3 and 5).
// Pure functions, no network: tested with `node worker/test/market.test.mjs`.

const NY = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/New_York", weekday: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
});
const DOW = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };

export function nyParts(date) {
  const p = Object.fromEntries(NY.formatToParts(date).map((x) => [x.type, x.value]));
  return { dow: DOW[p.weekday], hour: Number(p.hour), minute: Number(p.minute), label: `${p.weekday} ${p.hour}:${p.minute} New York` };
}

// Closed hours (notebook step 3a): 17:00–18:00 NY daily, Friday from 17:00, all Saturday, Sunday before 18:00.
export function nyClosed(date) {
  const { dow, hour } = nyParts(date);
  return hour === 17 || (dow === 5 && hour >= 17) || dow === 6 || (dow === 0 && hour < 18);
}

export function closedReason(date) {
  const { dow, hour } = nyParts(date);
  if (dow === 6 || (dow === 5 && hour >= 17) || (dow === 0 && hour < 18)) return "weekend: market closed from Friday 17:00 to Sunday 18:00 New York";
  if (hour === 17) return "scheduled daily break, 17:00–18:00 New York";
  return null;
}

// Minutes of OPEN market between two instants (5-minute steps). Used for the 2-hour staleness test,
// so the weekend and the daily break do not count as feed delay.
export function openMinutesBetween(fromMs, toMs) {
  const STEP = 5 * 60 * 1000;
  let n = 0;
  for (let t = fromMs; t < toMs; t += STEP) if (!nyClosed(new Date(t))) n += 5;
  return n;
}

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

// Wilder ATR(14) on H1 bars; ATR% = 100 * ATR / close of the same bar.
export function wilderAtr(bars, n = 14) {
  if (bars.length < n + 1) return null;
  const tr = bars.map((b, i) => (i === 0 ? b.h - b.l : Math.max(b.h - b.l, Math.abs(b.h - bars[i - 1].c), Math.abs(b.l - bars[i - 1].c))));
  let atr = tr.slice(0, n).reduce((a, x) => a + x, 0) / n;
  for (let i = n; i < tr.length; i++) atr = (atr * (n - 1) + tr[i]) / n;
  const last = bars[bars.length - 1];
  return { atr_usd: atr, atr_pct: (100 * atr) / last.c, close: last.c, bar_open_utc: new Date(last.t).toISOString() };
}

// Build the live block the page and the model see. Rule 3: closed market or a newest closed bar more than
// 2 hours of open market old -> status "closed" / "stale" (every session Stand aside, applied by the policy code).
export function buildLive({ values, quote, nowMs }) {
  const now = new Date(nowMs);
  const { kept, log } = cleanBars(parseBars(values), nowMs);
  const atr = wilderAtr(kept);
  const newest = kept[kept.length - 1];
  const newestCloseMs = newest ? newest.t + 3600e3 : null;
  const ageOpenMin = newest ? openMinutesBetween(newestCloseMs, nowMs) : null;
  const reason = closedReason(now);
  const quoteMs = quote && quote.last_quote_at ? Number(quote.last_quote_at) * 1000 : null;

  let status = "ok";
  let status_reason = null;
  if (reason) { status = "closed"; status_reason = reason; }
  else if (!atr) { status = "stale"; status_reason = "not enough clean H1 bars to compute ATR(14)"; }
  else if (ageOpenMin > 120) { status = "stale"; status_reason = `newest closed H1 bar is ${ageOpenMin} minutes of open market old (limit 120)`; }

  return {
    source: "Twelve Data, XAU/USD 1h time series (timezone UTC) and quote",
    computed_utc: now.toISOString(),
    new_york_time: nyParts(now).label,
    status, status_reason,
    atr_h1_usd: atr ? round(atr.atr_usd, 4) : null,
    atr_h1_pct: atr ? round(atr.atr_pct, 4) : null,
    atr_bar_open_utc: atr ? atr.bar_open_utc : null,
    newest_closed_bar_close_utc: newestCloseMs ? new Date(newestCloseMs).toISOString() : null,
    newest_bar_age_open_minutes: ageOpenMin,
    bars: log,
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
