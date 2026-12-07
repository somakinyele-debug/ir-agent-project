# Phase 2: Evidence tool

**Goal:** give the agent one safe, read-only way to look at the evidence.

## Why a tool instead of pasting everything in

The workbook has many sheets and hundreds of rows. A tool lets the agent ask focused questions ("all sign-ins for this user after 13:00"), get exact rows back, and cite them. It also controls what the agent can see and do.

## What gets built

| File | Purpose |
|---|---|
| `src/evidence.py` | Loads every sheet of the workbook into memory once, read-only |
| `src/tools.py` | Defines the `query_evidence` tool and its schema for Claude |

## How `query_evidence` works

The agent sends a request like:

```json
{
  "sheet": "T1 Sign-ins",
  "filters": {"User": "user003@contoso.example"},
  "time_from": "2026-12-01T13:00",
  "time_to":   "2026-12-01T18:00",
  "columns": ["Evidence ID", "UTC", "IP", "Country", "Risk"]
}
```

The tool returns the matching rows, with the evidence ID always included.

**Supported actions:**
- `list_sheets`: shows sheet names, columns, and row counts
- `query`: filters by exact column values, time range, or evidence IDs
- `count`: returns counts grouped by a column (so totals come from code, not AI arithmetic)

## Safety rules built into the tool

- **Read-only:** no write, edit, or delete functions exist.
- **Row limit:** large results are capped and the agent is told to narrow its query.
- **Evidence ID always returned:** so every result can be cited.
- **Clear errors:** a bad sheet or column name returns a helpful message instead of crashing.
- **Data stays data:** text inside cells is never treated as instructions.

## Verify

Test the tool by hand before connecting it to the agent:

```bash
python -c "from src.tools import query_evidence; print(query_evidence({'action': 'list_sheets'}))"
python -c "from src.tools import query_evidence; print(query_evidence({'action': 'query', 'sheet': 'T1 Sign-ins', 'filters': {'User': 'user003@contoso.example'}}))"
```

Check the output against the workbook by eye: same rows, same values.

## Done when

- [ ] All sheets load without errors
- [ ] Filters, time ranges, and evidence ID lookups return the correct rows
- [ ] Counts match a manual count in Excel for at least two sheets

## Verification log

| Date | Check | Result |
|---|---|---|
| 2026-12-07 | Tool returns correct rows for user003 sign-ins (SN3, S3) | ✅ Pass |
| 2026-12-07 | Credential submission count: 8 Yes / 17 Unknown | ✅ Pass |
| 2026-12-07 | T4 Privileged accounts count by MFA matched Excel filter | ✅ Pass |
| 2026-12-07 | T2 Process and files rows for FIN-LAP-023 matched Excel filter | ✅ Pass |
