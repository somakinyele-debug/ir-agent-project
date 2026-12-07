# Phase 3: Agent brain

**Goal:** teach the agent how to investigate, and let it work through a ticket on its own.

## What gets built

| File | Purpose |
|---|---|
| `src/prompts.py` | System prompt: role, environment, investigation rules, response template |
| `src/agent.py` | The loop: send the ticket, run the tool calls, return the final response |

## The system prompt

It has four parts:

1. **Role:** a corporate cybersecurity engineer investigating tickets in a hybrid Microsoft environment (AD, Entra ID, M365, Intune, Defender XDR, Azure).
2. **Investigation method:**
   - Start with `list_sheets`, then query only what the ticket needs.
   - Build a timeline from timestamps.
   - Correlate across sheets using shared users, devices, IPs, and message IDs.
3. **Rules:**
   - Cite an evidence ID for every factual claim.
   - Label each finding *Observed*, *Hypothesis*, or *Evidence gap*.
   - Missing events don't prove nothing happened.
   - Label every action *Proposed* or *Completed*.
   - Write KQL for Defender XDR advanced hunting.
   - Never invent evidence, IPs, users, or results.
4. **Response template:** the header fields plus the eight required sections.

## The agent loop

```
send ticket + system prompt
loop:
    Claude replies
    if it asked to use the tool → run query_evidence → send results back
    if it gave a final answer   → stop
    if the turn limit is reached → stop and report
```

**Settings:**
- Model: Claude Sonnet
- Low temperature for consistent, less inventive answers
- Turn limit (e.g. 25 tool calls) to cap cost and prevent endless loops
- Each run's token usage is logged so costs stay visible

## Verify

Run a small test question before a full ticket:

```bash
python run.py --question "How many users received the phishing email, and how many clicked?"
```

Check that the agent called the tool, that its numbers match the workbook, and that it cited evidence IDs.

## Done when

- [ ] The agent uses the tool instead of guessing
- [ ] Answers to test questions match the workbook
- [ ] The turn limit and usage logging work

## Verification log

| Date | Check | Result |
|---|---|---|
| 2026-12-07 | Test question: phishing recipients and clicks (8 tool calls, $0.07) | ✅ All claims matched the workbook |
| 2026-12-07 | Agent explained the 160 vs. 150 email gap (10 benign "Maintenance notice" emails, EN0–EN9) | ✅ Confirmed |
