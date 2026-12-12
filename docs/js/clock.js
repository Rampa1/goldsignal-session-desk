// Market clock shared by the page and the Worker (the Worker bundles this file).
// Same closed-hours rule as notebook/analysis.ipynb step 3a.

const HOUR = 3600e3;
const NY = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/New_York", weekday: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
});
const LDN = new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/London", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const DOW = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };

export function nyParts(date) {
  const p = Object.fromEntries(NY.formatToParts(date).map((x) => [x.type, x.value]));
  return { dow: DOW[p.weekday], hour: Number(p.hour), minute: Number(p.minute), label: `${p.weekday} ${p.hour}:${p.minute} New York` };
}

// Closed hours: 17:00–18:00 NY daily, Friday from 17:00, all Saturday, Sunday before 18:00.
export function nyClosed(date) {
  const { dow, hour } = nyParts(date);
  return hour === 17 || (dow === 5 && hour >= 17) || dow === 6 || (dow === 0 && hour < 18);
}

// "weekend", "break" or null (open).
export function marketState(date) {
  const { dow, hour } = nyParts(date);
  if (dow === 6 || (dow === 5 && hour >= 17) || (dow === 0 && hour < 18)) return "weekend";
  if (hour === 17) return "break";
  return null;
}

// Minutes of OPEN market between two instants (5-minute steps): the weekend and the daily break do not count.
export function openMinutesBetween(fromMs, toMs) {
  const STEP = 5 * 60 * 1000;
  let n = 0;
  for (let t = fromMs; t < toMs; t += STEP) if (!nyClosed(new Date(t))) n += 5;
  return n;
}

// Trading day = 24 h from an open at 23:00 UTC.
export function dayOpenAtOrBefore(ms) {
  const d = new Date(ms);
  let o = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate(), 23);
  if (o > ms) o -= 24 * HOUR;
  return o;
}

// A trading day trades if the market is open 3 h after its open (02:00 UTC). Fri/Sat 23:00 UTC opens -> false.
// Public holidays are not modelled (stated limit).
export function isTradingDay(openMs) {
  return !nyClosed(new Date(openMs + 3 * HOUR));
}

// Decision deadline: 22:45 London on the UTC date of the 23:00 UTC open (22:45 UTC in winter, 21:45 UTC in summer).
export function decisionDeadline(openMs) {
  const d = new Date(openMs);
  for (const h of [22, 21]) {
    const t = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate(), h, 45);
    if (LDN.format(new Date(t)) === "22:45") return t;
  }
  throw new Error("no 22:45 London on that date");
}
