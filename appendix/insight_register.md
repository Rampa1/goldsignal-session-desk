# Insight register

Source: `notebook/analysis.ipynb` (section numbers in brackets), run on 12 Dec 2026 over the full 15-minute file: 494,235 raw rows, 489,044 clean, 11 Jun 2004 to 30 Jan 2026. Every figure below is reproduced by rerunning the notebook.

**History used by the policy: the full file** (hit rates and ATR(H1) % P90/P97). Chosen by the Head of Trading Operations on 12 Dec 2026; see insight 4 for what that choice changes.

**Brief requirements.** *Only scale reveals:* insight 1 (20,768 touches against 5 placebo runs), insight 3 (354 bars hidden in daylight-saving gap weeks over five years), insight 4 (a 20-year trend: ATR % quiet in 2017–19 and 2023, high in 2026), insight 5 (a segment, support vs resistance, that behaves differently) insight 8 (the brake backtest over 34,911 session-days) and insight 9 (scheduled releases over 20 years). *Would have misled at face value:* insight 2, the dollar-range trap.

---

## 1. The 20-year hit rate is not evidence that the zones work (lead insight) [§11, check 3]

- **Question.** Do the fractal zones themselves predict reversals, or would any price level near them do as well?
- **How checked.** A placebo test (§11, check 3): every real zone shifted 1–3 × ATR(H1), run through the same touch and outcome code over 5 seeds; differences given in standard errors.
- **Answer.** Random price levels do as well as the fractal zones, or better. Each real zone was copied and shifted 1–3 × ATR(H1) up or down. The copies were run through the same touch and outcome code, over 5 seeds. Across all sessions the copies score **0.563**; the real zones score **0.532**.
- **By session (full history, real − placebo).** ldn_ny_overlap +0.005 (0.8 standard errors), ny_pm −0.003, ny_late +0.002: no edge. london_mid −0.036, tokyo −0.038, asia_early −0.029, london_open −0.074: the real zones do *worse*.
- **The session ranking survives.** The overlap scores highest for random levels too (0.606). What the hit rate measures is how often the desk's outcome rule (a 1 × ATR move before a close 0.25 × ATR beyond the zone) pays off in each session's price behaviour.
- **What it changes.** Rule 2 keeps the hit rate as its qualifier (decision 12 Dec 2026), relabelled **"session reversal rate under the desk's rule"**. The page, memo and deck state that the zones themselves showed no edge over random levels. The tool says *which sessions suit the desk's reversal rule*, not *that the zones predict reversals*.
- **Why not change the zones until they pass.** That would be data snooping: trying definitions until one beats the placebo, on the same data.

## 2. The dollar-range trap [§5, §7, §8]

- **Question.** Has gold become more volatile over the 22 years, and does a dollar measure answer that fairly?
- **How checked.** Median ATR(H1) computed in dollars and as a % of price for every year (§5; `atr_by_year` in the summary), and the spread test run on both the full-history and the last-3-year median ranges (§7).
- **Answer.** Read in dollars, gold looks nine times more volatile now than in 2004. The median ATR(H1) was **$1.09 in 2004 and $9.72 in 2025**. As a share of price it hardly moved: **0.26 % against 0.29 %**. Gold went from about $384 to about $4,900.
- **Where it misleads.** Measured on full-history medians, the typical 15-minute range fails the spread test (≥ 4 × spread) for **asia_early ($1.04 < $1.60)** and **tokyo ($1.07 < $1.40)**, because 2004–2010 ranges drag the medians down. Measured on the last 3 years ($1.73 and $2.25), both pass. Only ny_late fails ($1.44 < $2.00).
- **What it changes.** A spread is a dollar cost paid at today's prices, so it is compared with the **last-3-year** median range (decision 12 Dec 2026). Volatility thresholds use **ATR as a % of price**, never dollars.

## 3. The data's clock was wrong for five years of the file [§2, §6]

- **Question.** Which clock are the file's timestamps on, so that each bar lands in the right UTC session?
- **How checked.** Server-hour-00 bars located week by week against US and EU summer-time dates (§2), and the file's hourly closes matched to Twelve Data's 1-hour bars on a normal day (11 Feb 2025) and a gap day (18 Mar 2025).
- **Answer.** The documented rule, server time = New York + 7 h, holds until Oct 2020. After that the server runs on UTC+2/+3 with **EU** summer-time dates. Evidence: in post-2020 weeks when the US and EU clocks disagree, server hour 00 trades and hour 23 is empty. A Twelve Data cross-check (11 Feb vs 18 Mar 2025) confirms it.
- **Impact.** Under NY+7, **354** genuine 18:00 New York reopen bars would have been deleted as "closed hours", and **8,186** bars would sit in the wrong UTC hour. Under the hybrid rule, no bar falls in closed market hours: the cleaned file is internally consistent. Clean rows: **489,044** (the proposal had 488,691).
- **What it changes.** Session statistics now describe the real UTC windows the desk trades. Any future data refresh must keep the hybrid conversion.

## 4. The history choice decides whether london_mid trades [§7, §8, §10]

- **Question.** Should the thresholds come from the full 2004–2026 file or the last 3 years, and does the choice change the plan?
- **How checked.** Every rate and percentile computed over both histories (§7, §8), with the 3-year sampling error; the controlled change test (§10) then predicted and measured the effect of a threshold change.
- **Answer.** london_mid's rate is **0.537** over the full file and **0.481** over the last 3 years. On the full file it qualifies (≥ 0.50); on the last 3 years it would not. The 3-year sample is small (316 touches, ±0.028), so the drop is suggestive, not proven.
- **Thresholds.** The full-history ATR% P90s (0.40–0.47 %) sit above the last-3-year ones (0.38–0.42 %). The full file is the looser test.
- **What it changes.** With the full file (the policy choice), the plan before live checks funds overlap £3,000, london_mid £2,000 and london_open £2,000: **£7,000** of the £10,000. The last 3 years would fund £5,000. london_open's rate (0.501 full, 0.520 recent) is within about one standard error of 0.50. It is a marginal session under either history, and the first to drop out if `min_hit_rate` rises (change test, §10).

## 5. Support zones score higher than resistance zones [§7]

- **Question.** Do zones behave differently below price (support) and above it (resistance)?
- **How checked.** The same 20,768-touch table split by zone side (§7), then read against the placebo result (insight 1).
- **Answer.** The rate is **0.560 at support** against **0.504 at resistance**.
- **Caution.** Gold rose about thirteen-fold over the file. A long uptrend favours bounces off support whatever the levels are, so given insight 1, read this as the drift of the market, not a skill of support zones.
- **What it changes.** The policy does not trade direction (rule 6, "not covered"), so this changes no level. It is recorded so that nobody later adds a "buy support only" rule on this evidence.

## 6. The current market is above every session's P90 [§8, live check 12 Dec 2026]

- **Question.** Where does today's market sit against each session's 20-year history?
- **How checked.** The live Twelve Data figure compared with the stored P90/P97; the Worker later computed 0.5191 % for the same Friday bar over a 500-bar window, and test T4 (14 Dec) recomputed a live ATR independently from the source.
- **Answer.** Live ATR(H1) from Twelve Data was about **0.52 %** at the last bar before the weekend (Fri 11 Dec 2026, 21:00 UTC; rough figure from ~60 bars). That is above every session's P90 (0.40–0.47 %) and below every P97 (0.56–0.67 %). The 2026 median in the file was already 0.44 %, and the last bar in the file (30 Jan 2026) was 2.18 %.
- **Busy sessions are calmer as a share of their own history.** The overlap and ny_pm have the highest thresholds (P90 0.456 % and 0.470 %), so a given live ATR% hits them less hard than london_open (P90 0.399 %).
- **What it changes.** If this regime holds, rule 3 will cut most sessions by one level most evenings: the overlap at Trade reduced (£1,500) instead of full. The thresholds are working as designed, telling the desk the market is unusually volatile by 20-year standards. If the Head of Trading Operations believes the regime has changed for good, that is a threshold change under rule 7 (change_log, Risk Manager approval). The tool must not quietly re-baseline itself.

## 7. The live feed never goes quiet, even at the weekend [live check 12 Dec 2026]

- **Question.** Can the live feed itself tell the tool that the market is closed?
- **How checked.** Twelve Data's 1-hour bars and quote read over the weekend of 12 Dec 2026 (the quote also reports `is_market_open: true` then); the Worker's clock rule is covered by `npm test`.
- **Answer.** Twelve Data's XAU/USD 1h series keeps printing near-flat bars (range about $0.20) through the weekend and the daily break. Its clock is UTC+11 in December.
- **What it changes.** Rule 3's "newest bar more than 2 hours old" test alone would never declare the market closed. The Worker must decide closed hours **by the clock** (New York 17:00–18:00 daily, Friday 17:00 to Sunday 18:00). Before computing ATR it must drop those bars and any flat bars, exactly as the notebook's cleaning does. Otherwise weekend filler would drag the live ATR down and make the market look calmer than it is.

## 8. The volatility brake works on average, but misses 40 % of wide days [§13]

- **Question.** Does cutting a session when ATR(H1) % at 22:45 is above its P90 (and standing it aside above P97) actually take risk off on the sessions that turn out most volatile?
- **Answer.** Yes, on average. In a walk-forward replay of 5,240 trading days (2006 – Jan 2026; thresholds from earlier years only), sessions in the "cut" class had a median realised range of **1.69×** their usual, and "aside" **2.29×**, against **0.88×** for the rest. The order holds in all six enabled sessions. Across the three qualifying sessions, the plan put **5.1 %** of its risk on wide days (range above the session's earlier P90), against **8.8 %** for always-full, and committed 12 % less risk. But of 1,358 wide days, the plan was still at full size on **40.2 %**.
- **How checked.** Predictions were written in words before the run, and all three held. Thresholds are walk-forward, so no day is judged with figures that saw it. Realised ranges come from the clean 15-minute bars, independent of the ATR inputs. No trade rule or profit figure was invented (rule 6).
- **What it changes.** The policy's claim is "a brake, not an edge", and the data supports exactly that. The memo and deck present it as a risk discipline, and the pilot's scorecard tests the same thing live. The 40 % miss is why a person still decides, and why news after 22:45 goes to the Head of Trading Operations (rule 6). This is a finding only scale reveals: 34,911 session-days.

## 9. Scheduled releases: the FOMC and the US jobs report move gold; CPI and the ECB barely do [§14]

- **Question.** Which scheduled releases deserve rule 8's High (Stand aside) or Medium (Trade reduced) rating?
- **Answer.** Release-session median range against the session's usual range, 2006 – Jan 2026: **FOMC 2.43×** (New York afternoon, 79 decisions, wide on 53 % of them) → High. **US jobs report 1.46×** (overlap, 231 releases) → Medium. **ECB 1.06×** and **US CPI 1.05×** (overlap) → Low. The 22:45 ATR brake had already cut only 4–10 % of these days.
- **How checked.** Dates come only from official pages (BLS archive pages saved by the user, Fed calendars and statements, ECB releases); none were inferred. The rating cut-offs (1.5× and 1.2×, with at least 30 event-days) and the predictions were fixed before the run. The FOMC rating uses only statements that state their time (2016 on); the earlier ones give the same answer (2.45×). Bootstrap 95 % intervals are in the notebook.
- **What it overturned.** I predicted that CPI would widen the overlap as much as the jobs report did. It does not.
- **What it changes.** Rate the US jobs report Medium and FOMC High in the events tab. FOMC High changes no plan today, because the New York afternoon does not qualify. Rule 8 with these ratings covers 45 of the 546 wide days the plan traded at full size in the qualifying sessions (8 %): useful, not a cure. The Bank of England row in the tab (High) is a desk judgement: there was no complete date history to test it. This is a finding only scale reveals: 739 release-days against 30,000+ session-days.

---

### Limits recorded with these insights

- Original price source behind the Kaggle file not named by the uploader (checked on Kaggle's dataset record, 12 Dec 2026, version 11; licence CC0).
- The hit rate is a property of the outcome rule by session, not zone skill (insight 1).
- The last-3-year samples are small (75–877 touches per session).
- **The vendor file has two holes** (found by the backtest, 12 Dec 2026): no 15-minute bars from 13 Sep to 14 Oct 2025, or from 13 to 22 Jan 2026. The 1-hour file is missing the same dates. All counts and percentiles are over the bars that exist; in the backtest, those decisions are stale (Stand aside), as rule 3 says.
- Spreads are fictional Sheet values; the range test depends on them directly.
