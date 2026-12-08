# Appendix D: How AI was used

Team G01 built a small AI investigation agent for this assessment and used it as an analyst's assistant. This appendix explains what it did and how its work was checked.

**What the agent did**

- Read the synthetic evidence workbook through a single read-only query tool. It could filter, count and retrieve rows, but could not change the evidence, browse the web or run commands.
- Drafted each ticket response in the required eight-section structure, citing the Evidence ID behind every finding.
- Summarised the five reviewed responses into the shorter summary version of this report, without adding new facts.
- Drafted the executive summary from the five finished ticket responses.

**How its work was checked**

- An automated check confirmed that every cited Evidence ID exists in the workbook, and flagged any IP address, account or device name that did not match the rows cited next to it.
- The team reviewed every ticket by hand against the workbook. Issues found in review, such as a citation range that ran across a missing record (W8), were corrected and recorded in a tuning log.
- In the summary version, a check confirmed that no evidence was cited that did not appear in the full, reviewed response.
- Every query and command in this report is marked as untested unless the team ran it in the training environment.

**Responsibility**

The findings, conclusions and recommendations in this report are the team's. The agent sped up evidence analysis and drafting; the team verified the results and made the final decisions.

**Tools:** Python, the Anthropic Claude API (Claude Sonnet 5.5), pandas and pandoc.
