# Phase 5: Run and tune

**Goal:** run all five tickets, check the results against the evidence, and improve the agent where it falls short.

## Approach

Start with one ticket. Fix what's wrong. Only then run the rest. Problems found on the first ticket usually affect all of them, so fixing them early saves time and API cost.

## Steps

### 1. Run Ticket 1

```bash
python run.py --ticket INC0001001
python -m src.verify output/INC0001001.md
```

### 2. Review it by hand

Use this checklist:

- [ ] Do the counts match the workbook?
- [ ] Is every finding cited, and do the cited rows say what the response claims?
- [ ] Are Observed, Hypothesis, and Evidence gap labels used correctly?
- [ ] Did it catch the important details, or miss something you spotted yourself?
- [ ] Are any red herrings handled correctly (activity that looks suspicious but isn't)?
- [ ] Are all eight sections and header fields present?
- [ ] Are actions labeled Proposed or Completed?
- [ ] Do the KQL queries use real Defender XDR tables and columns?

### 3. Tune

Record each problem and the fix in a tuning log (`docs/05-run-and-tune/tuning-log.md`):

| Date | Ticket | Problem | Change made | Result |
|---|---|---|---|---|

Typical fixes:
- A rule the agent keeps breaking → make it more explicit in the system prompt
- A missed correlation → add that investigation step to the method
- Wrong KQL → add correct table names as reference in the prompt

### 4. Run Tickets 2–5

```bash
for t in INC0001002 INC0001003 INC0001004 INC0001005; do
  python run.py --ticket $t && python -m src.verify output/$t.md
done
```

Review each one with the same checklist.

### 5. Test the KQL

Run every KQL query in your training environment's Defender XDR advanced hunting. Note which ran successfully and which are proposed only because of licensing or lab limits.

## Done when

- [ ] All five tickets pass the citation check with no ❌ FAIL
- [ ] Each ticket has been reviewed by hand with the checklist
- [ ] KQL queries tested or clearly marked as untested
- [ ] Tuning log is up to date
