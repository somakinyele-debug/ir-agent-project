"""Build the combined Word report from the five reviewed ticket responses.

Usage:
    python make_report.py              # uses the saved executive summary if there is one
    python make_report.py --new-summary   # asks Claude to draft a fresh executive summary

Output: output/IR_Report_G01.docx
"""
import argparse
import re
import subprocess
from datetime import date
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

from src.agent import MODEL
from src.evidence import load_evidence
from src.outputs import extract_evidence_notes
from src.prompts import TICKET_IDS
from src.report_format import finish
from src.report_style import REFERENCE, build as build_style

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
SUMMARY_FILE = OUTPUT / "executive_summary.md"
AI_NOTE = ROOT / "templates" / "ai_use.md"
REPORT_MD = OUTPUT / "IR_Report_G01.md"
REPORT_DOCX = OUTPUT / "IR_Report_G01.docx"

TITLE = "Cybersecurity Incident Investigation Report"
SUBTITLE = "Five ITSM Tickets: Identity, Endpoint, Infrastructure and Cloud"
TEAM = "Team G01"

# Words and habits that make writing sound machine-generated
AVOID = [
    "delve", "robust", "landscape", "tapestry", "seamless", "leverage", "holistic",
    "it's worth noting", "it is worth noting", "in today's", "navigate", "underscore",
    "pivotal", "multifaceted", "furthermore", "moreover", "in conclusion", "crucial",
    "comprehensive", "ensure that", "a testament",
]

SUMMARY_PROMPT = """You are a senior cybersecurity engineer writing the executive summary of an
incident investigation report for company leadership. Below are five finished ticket responses.

Write the executive summary in Markdown, starting with the heading "# Executive summary".

Content:
- One short opening paragraph on the overall picture across all five tickets.
- A short paragraph for each ticket: what happened, how serious it is, and the business impact.
  Use real numbers, accounts and systems from the responses.
- "**Top recommendations**" followed by a numbered list of 5 to 7 actions, most urgent first.
- One closing paragraph saying which actions are proposed and still need validation.
- 500 to 750 words in total.

Style. This must read as if an experienced engineer wrote it:
- Plain, direct sentences. Vary sentence length. Active voice.
- Specific facts, not general claims. No filler and no hype.
- No em dashes. Use full stops, commas or colons instead.
- Do not use these words or phrases: {avoid}.
- Do not cite Evidence IDs in the summary; leadership doesn't need them.
- Only state facts that appear in the ticket responses. Do not add anything new.

The five ticket responses follow.
"""


def ticket_text(ticket_id):
    path = OUTPUT / f"{ticket_id}.md"
    if not path.exists():
        raise SystemExit(f"Missing {path}. Run: python run.py --ticket {ticket_id}")
    return path.read_text().strip()


def strip_evidence_notes(text):
    """The per-ticket Evidence notes rows are gathered into one appendix instead."""
    return re.sub(r"^##\s*Evidence notes\s*$.*?(?=^#\s|\Z)", "", text, flags=re.M | re.S | re.I).rstrip()


def draft_summary(tickets):
    load_dotenv()
    client = Anthropic()
    body = "\n\n---\n\n".join(tickets.values())
    with client.messages.stream(
        model=MODEL, max_tokens=8000,
        messages=[{"role": "user", "content": SUMMARY_PROMPT.format(avoid=", ".join(AVOID)) + "\n\n" + body}],
    ) as stream:
        response = stream.get_final_message()
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    text = re.sub(r"\s*—\s*", ", ", text)  # belt and braces: no em dashes
    SUMMARY_FILE.write_text(text + "\n")
    return text


def style_warnings(text):
    lower = text.lower()
    return [w for w in AVOID if w in lower]


def evidence_key():
    rows = []
    for sheet, df in load_evidence().items():
        prefixes = sorted({re.match(r"[A-Z]+", str(i)).group() for i in df["Evidence ID"]})
        rows.append(f"| {', '.join(prefixes)} | {sheet} | {len(df)} |")
    return "\n".join([
        "# Appendix A: Evidence key",
        "",
        "Every finding in this report cites an Evidence ID such as [S3] or [A5]. These are the "
        "values in the first column of each sheet of the evidence workbook, not Excel cell "
        "references. Each ID is unique across the workbook, and its letters show the sheet it "
        "comes from.",
        "",
        "| ID prefix | Workbook sheet | Rows |",
        "|---|---|---|",
        *rows,
    ])


def queries_appendix(tickets):
    """Collect every code block (KQL, PowerShell, CLI) with the ticket and section it came from."""
    parts = ["# Appendix B: Queries and commands", "",
             "All queries and commands from the ticket responses, collected in one place. "
             "Each is marked untested unless the team ran it in the training environment."]
    for ticket_id, text in tickets.items():
        section, blocks = "", []
        for m in re.finditer(r"^(##+ [^\n]+)$|^```(\w*)\n(.*?)^```", text, re.M | re.S):
            if m.group(1):
                section = m.group(1).lstrip("#").strip()
            else:
                blocks.append((section, m.group(2) or "text", m.group(3).rstrip()))
        if blocks:
            parts += ["", f"## {ticket_id}"]
            for section, lang, code in blocks:
                parts += ["", f"*{section}*", "", f"```{lang}", code, "```"]
    return "\n".join(parts)


def evidence_notes_appendix(tickets):
    """One two-column table per ticket; a single seven-column table is too cramped on a page."""
    lines = ["# Appendix C: Evidence notes", "",
             "The investigation notes for each ticket, as recorded in the Evidence notes sheet."]
    for ticket_id, text in tickets.items():
        notes = extract_evidence_notes(text)
        if notes:
            lines += ["", f"## {ticket_id}", "", "| Item | Notes |", "|---|---|"]
            lines += [f"| {k} | {v} |" for k, v in notes.items()]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Build the combined Word report.")
    parser.add_argument("--new-summary", action="store_true", help="Draft a fresh executive summary.")
    args = parser.parse_args()

    tickets = {t: ticket_text(t) for t in TICKET_IDS}

    if args.new_summary or not SUMMARY_FILE.exists():
        print("Drafting the executive summary...")
        summary = draft_summary(tickets)
    else:
        print(f"Using the saved summary: {SUMMARY_FILE}")
        summary = SUMMARY_FILE.read_text().strip()
    for word in style_warnings(summary):
        print(f"  Style note: the summary uses '{word}'. Consider rewording it in {SUMMARY_FILE.name}.")

    front = "\n".join([
        "---",
        f'title: "{TITLE}"',
        f'subtitle: "{SUBTITLE}"',
        f'author: "{TEAM}"',
        f'date: "{date.today():%B %Y}"',
        "---",
    ])
    report = "\n\n".join([
        front,
        summary,
        *(strip_evidence_notes(t) for t in tickets.values()),
        evidence_key(),
        queries_appendix(tickets),
        evidence_notes_appendix(tickets),
        AI_NOTE.read_text().strip(),
    ]) + "\n"
    REPORT_MD.write_text(report)

    if not REFERENCE.exists():
        build_style()
    subprocess.run(
        ["pandoc", str(REPORT_MD), "-o", str(REPORT_DOCX),
         "--reference-doc", str(REFERENCE), "--toc", "--toc-depth=2"],
        check=True,
    )
    finish(REPORT_DOCX)
    print(f"Report saved: {REPORT_DOCX}")
    print("When you open it in Word, click Yes to update fields so the table of contents fills in.")


if __name__ == "__main__":
    main()
