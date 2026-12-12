# Memo

**To:** Head of Trading Operations
**From:** Desk analytics (BDAIB Final Project)
**Date:** December 2026
**Subject:** Approve a 4-week paper pilot of the nightly session plan

## What the tool changes

Each evening the desk decides how to trade the next day's seven gold sessions. Until now that call rested on memory
and feel. The GoldSignal Session Desk turns it into a written plan by 22:45 London: for each session, Trade full,
Trade reduced or Stand aside, and how the £10,000 daily risk budget is shared. It combines 22 years of 15-minute
gold prices (489,044 bars), Twelve Data's live hourly prices, and our own Sheet of limits. Code applies the Decision
Policy. Claude Opus 5.5 only explains the result, and every figure shows its source and time.

It supports the nightly session plan. It must never decide alone: you approve or refuse it, and with no approval
every session stands aside. Entries, position sizes, price direction and news stay with you; compliance and capital
stay with the risk committee.

## Recommendation

Approve a four-week paper pilot. Fund only the three sessions whose reversal rate meets the 0.50 minimum: the
London–New York overlap (0.611), London mid-morning (0.537) and London open (0.501). Let live volatility cut them
back. Today's hourly volatility, 0.519 % of price, is above every session's 90th percentile, so the policy halves
committed risk from £7,000 to £3,500.

## The alternative explanation we tested

The obvious reading of a 61 % reversal rate in the overlap is that our price zones predict reversals. We tested that
by moving every zone to a random nearby level and re-running the same rule. Random levels scored 0.563 overall
against 0.532 for the real zones, and the overlap ranked first either way. The rate describes how each session's
prices behave, not skill in the zones. We keep it as a session filter, relabelled, and the page says so.

## What would reverse this

London open's rate is 0.5005, a hair above the minimum; one data refresh could drop it from the plan. Live volatility
above a session's 97th percentile (0.56–0.67 %) stands it aside. Both are applied by the policy, not by judgment on
the night. If the pilot shows the reduced-size sessions adding risk without return, the plan should be refused.

## The published case: SEC v Two Sigma

On 16 January 2025 the SEC fined Two Sigma $90 million. Staff could change model parameters "without review or
approval", and one modeler changed fourteen live models without approval, undetected for nearly two years (order,
paragraphs 2–3). For us, the lesson is that the model is only as safe as its change control. Only you change a
threshold, the Risk Manager approves, and every change and rehearsal is logged in the Sheet.

## Running cost

A measured answer costs about $0.053, so 1,000 questions a month is about $55. Pages and the Worker run on free
tiers. A cheaper brain (Claude Sonnet 5.5, about half the price) would keep every number the same, because code
computes them, but the wording may be weaker: our one test answer on it had a garbled phrase. A dearer brain adds
cost without changing the plan. The live feed is the larger cost for a real desk: Twelve Data's free plan is for
personal or internal use, and showing its data publicly needs its Venture plan at $149 a month.

## Risks and safeguards

| Risk | Safeguard |
|---|---|
| A wrong number | Key figures recomputed independently (all match); the policy is coded twice and both agree; the change test matched its prediction |
| A source going down | A stale or closed feed sets every session to Stand aside, with the last quote's time shown |
| A leaked key | Keys live only as Worker secrets, never in the page or the code; set a spend limit; replace the key with one command |
| Over-trust | You approve every plan; what-ifs are labelled REHEARSAL; the page shows exactly what Claude received; the zones' limits are disclosed |

## Sources

1. SEC, press release 2025-15, 16 January 2025, and Order 34-102207, paragraphs 2–3:
   https://www.sec.gov/files/litigation/admin/2025/34-102207.pdf
2. Twelve Data, Terms of Use (updated 28 November 2026) and pricing: https://twelvedata.com/terms
3. Anthropic, Claude API pricing (read 12 December 2026): https://platform.claude.com/docs/en/about-claude/pricing
4. N. Anugrah, *XAU/USD Gold Price Historical Data (2004–2026)*, Kaggle, CC0.
