# ir-agent-project

A cybersecurity engineer's AI agent for incident investigation. It analyzes log and telemetry evidence, cites every finding by evidence ID, and drafts structured ticket responses covering root cause, risk, containment, remediation, and closure, so the analyst still makes the final call. Built with Python and the Claude API.

## Why this exists

Security engineers spend a large share of their time on the same loop: pull evidence, connect the dots, decide how bad it is, fix it, and write it up. This project applies AI to that loop **without handing over the judgment**. The agent does the digging and the first draft. The engineer reviews, verifies, and signs off.

## How it works

```
Ticket ──► Agent ──► query_evidence tool ──► Evidence workbook (read-only)
              │              ▲
              │              └── asks as many questions as it needs
              ▼
     Draft ticket response ──► Evidence check script ──► Analyst review
```

1. The agent receives a ticket.
2. It queries the evidence workbook through a single read-only tool, filtering by user, device, time, or evidence ID.
3. It drafts a response in a fixed structure, citing an evidence ID for every finding.
4. A separate script confirms every cited evidence ID is real and matches the data.
5. The analyst reviews the response and makes the final call.

## Response structure

Every ticket response contains:

| Section | What it covers |
|---|---|
| Initial assessment | Severity, risk, and business impact |
| Investigation | Step-by-step procedures and tools |
| Root cause analysis | How the underlying cause is established |
| Containment | Actions to limit damage or exposure |
| Technical remediation | Configurations, commands, and queries |
| Validation and testing | How to verify the fix and roll back safely |
| Preventive measures | Controls to prevent recurrence |
| Ticket closure | Resolution notes and closure criteria |

## Guardrails against made-up findings

- **Evidence IDs required:** every finding cites the row it came from.
- **Automatic citation check:** a script confirms each cited ID exists and its key values match.
- **Labeled findings:** each one is marked *Observed*, *Hypothesis*, or *Evidence gap*.
- **Proposed vs. completed:** every action says whether it was done or only recommended.
- **Read-only, single tool:** the agent can't change evidence, browse the web, or run commands.
- **Human review:** nothing is final until the analyst approves it.

## Project layout

```
ir-agent-project/
├── README.md
├── .env.example        # template for your API key (the real .env is never committed)
├── run.py              # entry point: run the agent on a ticket
├── src/
│   ├── evidence.py     # loads the evidence workbook
│   ├── tools.py        # the query_evidence tool
│   ├── prompts.py      # system prompt and response template
│   ├── agent.py        # the agent loop
│   ├── outputs.py      # writes responses and evidence notes
│   └── verify.py       # evidence ID citation check
├── docs/               # one README per build phase
├── data/               # evidence files (not committed)
└── output/             # generated responses (not committed)
```

## Build phases

| Phase | Guide | Status |
|---|---|---|
| 1. Setup | [docs/01-setup](docs/01-setup/README.md) | ✅ |
| 2. Evidence tool | [docs/02-evidence-tool](docs/02-evidence-tool/README.md) | ✅ |
| 3. Agent brain | [docs/03-agent-brain](docs/03-agent-brain/README.md) | ✅ |
| 4. Outputs and guardrails | [docs/04-outputs-and-guardrails](docs/04-outputs-and-guardrails/README.md) | ☐ |
| 5. Run and tune | [docs/05-run-and-tune](docs/05-run-and-tune/README.md) | ☐ |
| 6. Report assembly | [docs/06-report-assembly](docs/06-report-assembly/README.md) | ☐ |

## Security notes

- API keys live only in `.env`, which is git-ignored.
- Evidence files and generated responses are git-ignored and never pushed.
- GitHub push protection is enabled to block accidental secret commits.
- The evidence used during development is synthetic. No live systems or real credentials are involved.

## Tech stack

Python 3 · Anthropic SDK (Claude Sonnet) · pandas · openpyxl · python-dotenv · WSL Ubuntu
