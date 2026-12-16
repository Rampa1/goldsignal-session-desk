# Memo

**To:** Head of Trading Operations
**From:** Desk analytics (BDAIB Final Project)
**Date:** December 2026
**Subject:** Approve a 4-week paper pilot of the nightly session plan as a risk discipline

## What the tool changes

The GoldSignal Session Desk turns the nightly call on the next day's seven gold sessions into a written plan by
22:45 London: Trade full, Trade reduced or Stand aside, within a £10,000 daily risk budget. It combines 22 years of
15-minute prices (489,044 bars), Twelve Data's live prices and our Sheet of limits. Code applies the Decision
Policy; Claude Opus 5.5 only explains, and every figure shows its source and time.

You approve or refuse it; with no approval every session stands aside.
Entries, position sizes, price direction and unscheduled news stay with you; capital stays with the risk
committee; compliance rulings go to compliance.

## Recommendation

Approve a four-week paper pilot as a **risk discipline**: it decides when, and how much, the desk may
risk in each session, not which way to trade. We have no evidence it adds profit. Fund only the three sessions meeting the 0.50 reversal-rate minimum: the London–New York
overlap (0.611), London mid-morning (0.537) and London open (0.501). On 12 December, hourly volatility, 0.519 % of price,
was above every session's 90th percentile, so the policy halved committed risk from £7,000 to £3,500.

**Backtest.** Replaying every trading day, 2006 to January 2026 (thresholds from earlier years only),
sessions the policy cut turned out 1.7 times as wide as usual, and those it stood aside 2.3 times. The plan put 5.1 %
of its risk on unusually wide days, against 8.8 % for always trading full. It was still at full size on 40 % of
them.

**Scheduled releases.** On official Fed decision days the New York afternoon was 2.4 times as wide as usual, and on
US jobs-report days the overlap 1.5 times; CPI and ECB days barely moved. The brake had cut only 4–10 % of such days,
so a High release in your events list stands its session aside; a Medium one halves it.

**Scorecard.** Log each plan and each session's range. The pilot passes if, given five or more cut sessions,
their median range exceeded the usual (true in 88 % of four-week periods since 2006), every plan was decided by 22:45,
no rehearsal value was left, and every change was logged. A fail triggers a review.

## The alternative explanation we tested

The overlap's 61 % reversal rate suggests our zones predict reversals. We moved
every zone to a random nearby level and re-ran the rule. Random levels scored 0.563 overall
against 0.532 for the real zones, and the overlap still ranked first. It describes each session's price
behaviour, not zone skill; we keep it as a session filter and say so.

## What would reverse this

London open's rate (0.5005) sits just above the minimum; one data refresh could drop it. Live volatility
above a session's 97th percentile (0.56–0.67 %) stands it aside. A second scorecard fail in a row means the brake is not working:
refuse the plan.

## The published case: SEC v Two Sigma

On 16 January 2025 the SEC fined Two Sigma $90 million. Staff could change model parameters "without review or
approval", and one modeler changed fourteen live models, undetected for nearly two years. The lesson: a model is only as safe as its change control, so only you change a threshold, the Risk Manager approves, and every change is logged.

## Running cost

A measured answer costs about $0.083: about $83 a month for 1,000 questions
(hosting not costed). Claude Sonnet 5.5 costs half as much and would keep every number, since code
computes them, but its one test answer had a garbled phrase. For a real desk: Twelve Data's free plan is internal-use only;
public display needs its Venture plan, $149 a month.

## Risks and safeguards

| Risk | Safeguard |
|---|---|
| A wrong number | Key figures recomputed independently; the policy is coded twice and both agree |
| A source failing | A stale or closed feed sets every session to Stand aside |
| A leaked key | Keys live only as Worker secrets; a $10 monthly spend limit; one command replaces a key |
| Over-trust | You approve every plan; what-ifs are labelled REHEARSAL; the page lists every source Claude was given, with its time |
| An unapproved change | The page flags any Sheet value not in the approved change log |

## Sources

1. SEC, press release 2025-15, 16 January 2025, and Order 34-102207, paragraphs 2–3:
   https://www.sec.gov/files/litigation/admin/2025/34-102207.pdf
2. Twelve Data, Terms of Use (updated 28 November 2026) and pricing: https://twelvedata.com/terms
3. Anthropic, Claude API pricing (read 12 December, re-checked 14 December 2026): https://platform.claude.com/docs/en/about-claude/pricing
4. N. Anugrah, *XAU/USD Gold Price Historical Data (2004–2026)*, Kaggle, CC0.
