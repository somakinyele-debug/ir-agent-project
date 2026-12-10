# ir-agent-project

A cybersecurity engineer's AI agent for incident investigation. It analyzes log and telemetry evidence, cites every finding by evidence ID, and drafts structured ticket responses covering root cause, risk, containment, remediation, and closure, so the analyst still makes the final call. Built with Python and the Claude API.

## Why this exists

Security engineers spend a large share of their time on the same loop: pull evidence, connect the dots, decide how bad it is, fix it, and write it up. This project applies AI to that loop **without handing over the judgment**. The agent does the digging and the first draft. The engineer reviews, verifies, and signs off.

## How it works

![Architecture overview](docs/images/architecture.png)

```
Ticket ──► Agent ──► query_evidence tool ──► Evidence workbook (read-only)
              │              ▲
              │              └── asks as many questions as it needs
              ▼
     Ticket response ──► Citation check ──► Analyst review
              │
              ├──► Summary version (about 3 pages per ticket) ──► Summary check
              │
              └──► Word reports: full and summary
```

1. The agent receives a ticket from the project brief.
2. It queries the evidence workbook through a single read-only tool, filtering by user, device, time or evidence ID, and counting with code rather than by eye.
3. It drafts a response in a fixed eight-section structure, citing an evidence ID for every finding.
4. A citation check confirms every cited ID exists and that the IPs, accounts and devices next to it match the cited rows.
5. The analyst reviews the response against the evidence and records any fixes in a tuning log.
6. A summariser produces a shorter version of each reviewed ticket, checked so that it cites nothing the full version didn't.
7. The report builder produces two Word documents: the full report and a summary report for meetings.

## Response structure

Every ticket response has a header (team, ticket ID, title, investigation date, priority, affected users and systems, status) and eight sections:

| Section | What it covers |
|---|---|
| 1. Initial assessment | Severity, risk and business impact |
| 2. Investigation | Step-by-step procedures, tools, and a timeline |
| 3. Root cause analysis | How the underlying cause is established |
| 4. Containment | Actions to limit damage or exposure |
| 5. Technical remediation | Configurations, commands and queries |
| 6. Validation and testing | How to verify the fix and roll back safely |
| 7. Preventive measures | Controls to prevent recurrence |
| 8. Ticket closure | Resolution notes and closure criteria |

## Guardrails against made-up findings

- **Evidence IDs required:** every finding cites the row it came from, e.g. [S3]. IDs are unique across the workbook, and the letters show the sheet (S = sign-ins, A = mailbox and roles, and so on).
- **Automatic citation check:** fails any ID that doesn't exist, and flags any IP, account or device that doesn't match the rows cited beside it or appears nowhere in the evidence.
- **Gaps are reported, not hidden:** a citation range can't run across a missing record. The agent splits the range and reports the gap as missing evidence.
- **Labeled findings:** each one is marked *Observed*, *Hypothesis* or *Evidence gap*.
- **Proposed vs. completed:** every action says whether it was done or only recommended.
- **Counts come from code:** totals use the tool's count action, and capped results (more than 50 rows) can't be used to draw conclusions.
- **Read-only, single tool:** the agent can't change evidence, browse the web or run commands.
- **Summary check:** the summary version can't cite any ID that isn't in the full, reviewed version.
- **Human review:** nothing is final until the analyst approves it.

## Usage

```bash
source .venv/bin/activate

# Investigate
python run.py --question "How many users clicked the phishing link?"   # quick test
python run.py --ticket INC0001001                                       # full ticket
python -m src.verify output/INC0001001.md                               # re-run the citation check

# Summarise
python summarize.py              # all five tickets (about $0.40)
python summarize.py --check      # re-check saved summaries, no API cost

# Build the Word reports
python make_report.py            # full report:    output/IR_Report_G01.docx
python make_report.py --summary  # summary report: output/IR_Report_G01_Summary.docx
# add --new-summary to draft a fresh executive summary
```

When a report opens in Word, click **Yes** to update fields so the table of contents fills in.

## Results

| Ticket | Topic | Evidence IDs cited | Citation check | Cost |
|---|---|---|---|---|
| INC0001001 | Phishing and identity compromise | 93 | ✅ Passed | $0.25 |
| INC0001002 | Ransomware and lateral movement | 74 | ✅ Passed | $0.20 |
| INC0001003 | Endpoint compliance failure | 18 | ✅ Passed | $0.20 |
| INC0001004 | Vulnerabilities and privileged access | 96 | ✅ Passed | $0.26 |
| INC0001005 | Azure misconfiguration and app credentials | 26 | ✅ Passed | $0.13 |

Run 2 shown. Total API cost for the whole project, including testing, re-runs, summaries and executive summaries, was a few dollars. Issues found in review and how they were fixed are recorded in the [tuning log](docs/05-run-and-tune/tuning-log.md).

## Project layout

```
ir-agent-project/
├── README.md
├── .env.example            # template for your API key (the real .env is never committed)
├── requirements.txt
├── run.py                  # run the agent on a question or a ticket
├── summarize.py            # summary version of each reviewed ticket, with checks
├── make_report.py          # builds the full and summary Word reports
├── src/
│   ├── evidence.py         # loads the evidence workbook, read-only
│   ├── tools.py            # the query_evidence tool
│   ├── prompts.py          # instructions, rules and response template
│   ├── agent.py            # the agent loop (streaming, tool-call cap, cost tracking)
│   ├── outputs.py          # saves responses, runs the check, writes evidence notes
│   ├── verify.py           # citation check
│   ├── report_style.py     # Word styles: fonts, colors, headings, page numbers
│   └── report_format.py    # table and code formatting in the Word reports
├── templates/
│   ├── reference.docx      # Word styles, full report
│   ├── reference-flow.docx # Word styles, summary report
│   └── ai_use.md           # "How AI was used" appendix
├── docs/                   # one guide per build phase, plus the tuning log
├── data/                   # evidence files (not committed)
└── output/                 # responses, summaries, logs and reports (not committed)
```

## Build phases

| Phase | Guide | Status |
|---|---|---|
| 1. Setup | [docs/01-setup](docs/01-setup/README.md) | ✅ |
| 2. Evidence tool | [docs/02-evidence-tool](docs/02-evidence-tool/README.md) | ✅ |
| 3. Agent brain | [docs/03-agent-brain](docs/03-agent-brain/README.md) | ✅ |
| 4. Outputs and guardrails | [docs/04-outputs-and-guardrails](docs/04-outputs-and-guardrails/README.md) | ✅ |
| 5. Run and tune | [docs/05-run-and-tune](docs/05-run-and-tune/README.md) | ✅ |
| 6. Report assembly | [docs/06-report-assembly](docs/06-report-assembly/README.md) | ✅ |

## How adaptable is it?

The agent decides its own next step, uses a tool, looks at the result, and keeps going until it's done. Nobody scripts the order of its queries. The code is in three layers, and only one is tied to this project:

| Layer | Files | Tied to this project? |
|---|---|---|
| **Engine** | `agent.py`, `run.py` | No. Works for any investigation. |
| **Evidence and checks** | `evidence.py`, `tools.py`, `verify.py` | Barely. Works with any Excel workbook whose sheets have an "Evidence ID" column. |
| **Instructions and reports** | `prompts.py`, `outputs.py`, `summarize.py`, `make_report.py` | Yes. Scenario, ticket IDs, brief format, response template and report layout. |

Pointing it at a different investigation mostly means rewriting `prompts.py`.

**Using it in day-to-day security work**

- **Different evidence:** replace the workbook with exports from real tools (Defender, Splunk, Tenable). Add an ID column to each export with a short script.
- **Different ticket format:** change the response template in `prompts.py` to match the organization's ticket or incident report format.
- **Live data instead of files:** add more tools, such as read-only Splunk searches or Defender advanced hunting through their APIs. The engine doesn't change; the agent just gets more tools to choose from.
- **Different work entirely**, such as vulnerability triage or a control assessment: new instructions and template, same engine.

**What needs care when moving to real systems**

- **Keep the citation property:** the check works because every piece of evidence has an ID. With live data, log every query result with an ID so findings stay traceable.
- **Keep tools read-only and a human in charge:** today the agent can only read a file. With live access, any action that changes a system should need a person's approval.

## Security notes

- The API key lives only in `.env`, which is git-ignored and readable only by its owner (`chmod 600`).
- Evidence files are read-only copies in `data/`; the agent writes evidence notes to a separate copy of the workbook.
- Evidence files, responses and reports are git-ignored and never pushed.
- The repository is private. GitHub push protection isn't available for private repositories on personal accounts, so `.gitignore` and checking `git status` before each commit are the safeguards.
- The evidence used is synthetic. No live systems or real credentials are involved.

## Tech stack

Python 3 · Anthropic SDK (Claude Sonnet 5.5) · pandas · openpyxl · python-docx · python-dotenv · pandoc · WSL Ubuntu 24.04
