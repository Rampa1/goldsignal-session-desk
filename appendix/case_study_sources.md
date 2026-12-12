# Case study sources: SEC v Two Sigma (read 12 Dec 2026)

Both are US government publications.

## Press release 2025-15

- URL: https://www.sec.gov/newsroom/press-releases/2025-15
- Dated **"Washington D.C., Jan. 16, 2025"**. Headline: "SEC Charges Two Sigma for Failing to Address Known
  Vulnerabilities in its Investment Models".
- Second body paragraph (opening): "According to the SEC's order, in or before March 2019, Two Sigma employees identified
  and recognized vulnerabilities in certain Two Sigma investment models that could negatively impact clients'
  investment returns, but Two Sigma waited until August 2023 to address the issues." The paragraph goes on to say the
  firm did not adopt written policies and procedures for these vulnerabilities, and failed to supervise an employee who
  made unauthorized changes to more than a dozen models.
- Penalty: "$90 million in civil penalties" ($45 million each for Two Sigma Investments LP and Two Sigma Advisers LP).
  The firm "voluntarily repaid impacted funds and accounts $165 million during the SEC's investigation." Settled
  without admitting or denying the findings.

## The order

- URL: https://www.sec.gov/files/litigation/admin/2025/34-102207.pdf. Exchange Act Release No. 102207 / Advisers Act
  Release No. 6824, **January 16, 2025**, Administrative Proceeding File No. 3-22418, *In the Matter of Two Sigma
  Investments, LP, and Two Sigma Advisers, LP*. 13 pages. The text was extracted from the PDF with pypdf.
- **Paragraph 2 (page 2):** "beginning in at least March 2019, Two Sigma employees expressed concern that numerous Two
  Sigma personnel had unfettered read and write access to a firm database that stored Model "parameters"…" and
  "that such personnel could make changes to these Model parameters without review or approval and that such changes
  could materially impact Two Sigma's investment decisions for its clients. Despite Two Sigma employees identifying and
  providing senior management with proposed solutions, TSI failed to reasonably address these vulnerabilities for
  years."
- **Paragraph 3 (page 2):** "between November 2021 and August 2023, TSI failed to supervise one of its modelers, Modeler
  A, who had read and write access to this database and changed Model parameters without approval for fourteen Models
  that Two Sigma was using in live trading." The changes "went undetected until August 2023". Some funds and accounts
  over-performed by more than $400 million and others under-performed by about $165 million, which was repaid in
  December 2023 and January 2024.
- **Paragraph 4 (page 3):** "Two Sigma failed to adopt and implement written policies and procedures to address the
  recognized access control vulnerabilities to the Models described above."
- **Paragraph 5 (page 3):** both firms "violated Sections 206(2) and 206(4) of the Advisers Act and Rule 206(4)-7
  thereunder"; TSI also failed reasonably to supervise Modeler A (Section 203(e)(6)).
- Paragraph 6 (page 3): a separate whistleblower-rule violation (Exchange Act Rule 21F-17(a), separation agreements).
  Not relevant to this tool.

## Link to this tool

| What went wrong at Two Sigma (order ¶) | This tool's control |
|---|---|
| Parameters changed "without review or approval" (¶2) | Rule 7: only the Head of Trading Operations changes a threshold, and the Risk Manager approves |
| Changes "went undetected until August 2023" (¶3) | Every change goes in the `change_log` tab (date, old, new, reason, who, approver), shown on the page; the summary is frozen and versioned |
| "unfettered read and write access" (¶2) | The Sheet is shared view-only; the page and Worker only read it; keys live only as Worker secrets |
| No written policies for the known vulnerability (¶4) | A written Decision Policy, applied by one shared code module, with tests; rehearsal values are labelled, warned about and cleared |
| Thresholds affect decisions silently | The change test shows the effect of a threshold change before use (0.50 → 0.55: £7,000 → £3,000) |
