# Phase 4: Outputs and guardrails

**Goal:** save the agent's work in usable formats and automatically catch made-up citations.

## What gets built

| File | Purpose |
|---|---|
| `src/outputs.py` | Writes each ticket response to Markdown and fills the Evidence notes sheet |
| `src/verify.py` | Checks every cited evidence ID against the workbook |

## Outputs

**Ticket responses:** one file per ticket, e.g. `output/INC0001001.md`, containing:
- Header: name, ticket ID, title, investigation date, priority, affected users and systems, status
- The eight required sections

**Evidence notes:** the agent's notes go into a **copy** of the workbook (`output/evidence_notes.xlsx`). The original in `data/` is never modified. Columns:
- Evidence IDs
- Observation
- Hypothesis
- Additional evidence needed
- Proposed action
- Validation

**Run log:** `output/logs/` keeps each run's tool calls and token usage, for review and troubleshooting.

## The citation check (`verify.py`)

After each ticket response is written:

1. Pull out every evidence ID cited in the response.
2. Confirm each ID exists in the workbook.
3. For each cited ID, compare the key values mentioned nearby (user, device, IP, time) against the real row.
4. Write a report: `output/INC000100X_verify.txt`.

| Result | Meaning |
|---|---|
| ✅ PASS | ID exists and values match |
| ⚠️ CHECK | ID exists, but a nearby value doesn't match. Review by hand |
| ❌ FAIL | ID doesn't exist. The citation is invented |

Any ❌ FAIL means the response is rejected until it's fixed.

## Verify

```bash
python run.py --ticket INC0001001
python -m src.verify output/INC0001001.md
```

Then plant a fake ID (e.g. `ZZ999`) in a copy of the response and confirm the check catches it.

## Done when

- [ ] Responses are saved with all header fields and eight sections
- [ ] The original workbook is unchanged after a run
- [ ] The citation check catches a planted fake ID

## Verification log

| Date | Check | Result |
|---|---|---|
| 2026-12-07 | Planted fake ID (ZZ999) and wrong IP in a test response | ✅ FAIL and CHECK raised as expected |
| 2026-12-07 | Ticket 1 full run: 12 tool calls, 238 citations, $0.23 | ✅ PASSED |
| 2026-12-07 | Evidence notes claims spot-checked against T1 Sign-ins and Mailbox sheets | ✅ All correct |
| 2026-12-07 | False CHECK on an email inside a longer cell (A1) | 🔧 Fixed: check now matches text inside cells |
| 2026-12-07 | Output limit raised from 16,000 to 32,000 tokens (Ticket 1 used 14,264) | 🔧 Fixed |
