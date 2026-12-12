# Memo

**To:** Head of Trading Operations
**From:** Desk analytics (BDAIB Final Project)
**Date:** December 2026
**Subject:** Approve a 4-week paper pilot of the nightly session plan as a risk discipline

## What the tool changes

The GoldSignal Session Desk turns the nightly call on the next day's seven gold sessions into a written plan by
22:45 London: Trade full, Trade reduced or Stand aside, within a £10,000 daily risk budget. It combines 22 years of
15-minute prices (489,044 bars), Twelve Data's live prices and our own Sheet of limits. Code applies the Decision
Policy; Claude Opus 5.5 only explains, and every figure shows its source and time.

It must never decide alone: you approve or refuse it, and with no approval
every session stands aside. Entries, position sizes, price direction and news stay with you; compliance and capital
stay with the risk committee.

## Recommendation

Approve a four-week paper pilot of the plan as a **risk discipline**: it decides when, and how much, the desk may
risk in each session, not which way to trade. We have no evidence that it adds profit. Fund only the three sessions whose reversal rate meets the 0.50 minimum: the London–New York
overlap (0.611), London mid-morning (0.537) and London open (0.501). Today's hourly volatility, 0.519 % of price,
is above every session's 90th percentile, so the policy halves committed risk from £7,000 to £3,500.

**Backtest.** Replaying every trading day from 2006 to January 2026 (thresholds from earlier years only),
sessions the policy cut turned out 1.7 times as wide as usual, and those it stood aside 2.3 times. The plan put 5.1 %
of its risk on unusually wide days, against 8.8 % for always trading full. It was still at full size on 40 % of
them: a 22:45 reading cannot see later news.

**Scorecard.** Log each plan and each session's actual range. The pilot passes if, given five or more cut sessions,
their median range exceeded the usual (true in 88 % of four-week periods since 2006), every plan was decided by 22:45,
no rehearsal value was left, and every change was logged. A fail triggers a review.

## The alternative explanation we tested

A 61 % reversal rate in the overlap suggests our price zones predict reversals. We moved
every zone to a random nearby level and re-ran the same rule. Random levels scored 0.563 overall
against 0.532 for the real zones, and the overlap ranked first either way. The rate describes how each session's
prices behave, not skill in the zones. We keep it as a session filter, and the page says so.

## What would reverse this

London open's rate (0.5005) sits a hair above the minimum; one data refresh could drop it. Live volatility
above a session's 97th percentile (0.56–0.67 %) stands it aside. A second scorecard fail in a row means the brake is not working:
refuse the plan.

## The published case: SEC v Two Sigma

On 16 January 2025 the SEC fined Two Sigma $90 million. Staff could change model parameters "without review or
approval", and one modeler changed fourteen live models without approval, undetected for nearly two years (order,
paragraphs 2–3). The lesson: a model is only as safe as its change control. Only you change a threshold, the Risk Manager approves, and every change and rehearsal is logged in the Sheet.

## Running cost

A measured answer costs about $0.053, so 1,000 questions a month is about $55 for the brain
(hosting not costed). A cheaper brain (Claude Sonnet 5.5, about half the price) would keep every number the same, because code
computes them, but the wording may be weaker: our one test answer on it had a garbled phrase. A dearer brain would cost more and change
no number. For a real desk the feed costs more: Twelve Data's free plan is internal-use only;
public display needs its Venture plan, $149 a month.

## Risks and safeguards

| Risk | Safeguard |
|---|---|
| A wrong number | Key figures recomputed independently (all match); the policy is coded twice and both agree |
| A source going down | A stale or closed feed sets every session to Stand aside |
| A leaked key | Keys live only as Worker secrets, never in the page or the code; set a spend limit; replace the key with one command |
| Over-trust | You approve every plan; what-ifs are labelled REHEARSAL; the page shows exactly what Claude received; the zones' limits are disclosed |

## Sources

1. SEC, press release 2025-15, 16 January 2025, and Order 34-102207, paragraphs 2–3:
   https://www.sec.gov/files/litigation/admin/2025/34-102207.pdf
2. Twelve Data, Terms of Use (updated 28 November 2026) and pricing: https://twelvedata.com/terms
3. Anthropic, Claude API pricing (read 12 December 2026): https://platform.claude.com/docs/en/about-claude/pricing
4. N. Anugrah, *XAU/USD Gold Price Historical Data (2004–2026)*, Kaggle, CC0.
