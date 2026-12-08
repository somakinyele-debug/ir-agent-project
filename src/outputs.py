"""Save a ticket response, run the citation check, and record the Evidence notes row."""
import re
import shutil
from pathlib import Path

import openpyxl

from src.verify import report

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "output"
ORIGINAL = ROOT / "data" / "evidence.xlsx"
NOTES_FILE = OUTPUT / "evidence_notes.xlsx"
NOTES_COLUMNS = [
    "Evidence IDs", "Observation", "Hypothesis",
    "Additional evidence needed", "Proposed action", "Validation",
]


def extract_evidence_notes(text):
    """Pull the first data row of the '## Evidence notes' table. Returns a dict, or None if missing."""
    section = re.search(r"^##\s*Evidence notes\s*$(.*?)(?=^#|\Z)", text, re.M | re.S | re.I)
    if not section:
        return None
    rows = [l for l in section.group(1).splitlines() if l.strip().startswith("|")]
    # rows[0] is the header, rows[1] the |---| divider, rows[2] the first data row
    if len(rows) < 3:
        return None
    cells = [c.strip() for c in rows[2].strip().strip("|").split("|")]
    if len(cells) != len(NOTES_COLUMNS):
        return None
    return dict(zip(NOTES_COLUMNS, cells))


def write_evidence_notes(ticket_id, notes):
    """Write one ticket's notes into a COPY of the workbook. The original is never opened for writing."""
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if not NOTES_FILE.exists():
        shutil.copyfile(ORIGINAL, NOTES_FILE)  # copies content only, so the copy is writable
    wb = openpyxl.load_workbook(NOTES_FILE)
    ws = wb["Evidence notes"]
    headers = [c.value for c in ws[1]]
    for row in ws.iter_rows(min_row=2):
        if row[0].value == ticket_id:
            for col_name, value in notes.items():
                row[headers.index(col_name)].value = value
            break
    else:
        raise ValueError(f"{ticket_id} not found in the Evidence notes sheet")
    wb.save(NOTES_FILE)


def finalize_ticket(ticket_id, text):
    """Save the response, check it, and record its notes. Returns a short summary for the screen."""
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT / f"{ticket_id}.md"
    text = text[m.start():] if (m := re.search(r"^# ", text, re.M)) else text  # drop stray text before the title
    path.write_text(text)

    verify_text, failed = report(path)

    notes = extract_evidence_notes(text)
    if notes:
        write_evidence_notes(ticket_id, notes)
        notes_msg = f"Evidence notes written to {NOTES_FILE.name}"
    else:
        notes_msg = "Evidence notes row NOT found in the response, so nothing was written"

    return "\n".join([
        f"Response saved: {path}",
        f"Citation report: {path.with_name(path.stem + '_verify.txt')}",
        notes_msg,
        "",
        verify_text,
    ]), failed
