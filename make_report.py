"""Build the combined Word report from the five reviewed ticket responses.

Usage:
    python make_report.py                  # full report
    python make_report.py --summary        # summary version (~20 pages), from output/summary/
    add --new-summary to either one to draft a fresh executive summary

Output: output/IR_Report_G01.docx or output/IR_Report_G01_Summary.docx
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
from src.report_style import REFERENCE, REFERENCE_FLOW, build as build_style

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
AI_NOTE = ROOT / "templates" / "ai_use.md"
PAGE_BREAK = '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```'

VERSIONS = {
    "full": {
        "tickets": OUTPUT, "summary": OUTPUT / "executive_summary.md",
        "name": "IR_Report_G01", "toc_depth": 2, "flow": False,
        "length": ("500 to 750 words in total", "A short paragraph for each ticket", "5 to 7 actions"),
    },
    "summary": {
        "tickets": OUTPUT / "summary", "summary": OUTPUT / "executive_summary_short.md",
        "name": "IR_Report_G01_Summary", "toc_depth": 1, "flow": True,
        "length": ("350 to 420 words in total, so it fits on one page", "One or two sentences for each ticket", "5 actions"),
    },
}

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
- {per_ticket}: what happened, how serious it is, and the business impact.
  Use real numbers, accounts and systems from the responses.
- "**Top recommendations**" followed by a numbered list of {actions}, most urgent first.
- One closing paragraph saying which actions are proposed and still need validation.
- {total}.

Style. This must read as if an experienced engineer wrote it:
- Plain, direct sentences. Vary sentence length. Active voice.
- Specific facts, not general claims. No filler and no hype.
- No em dashes. Use full stops, commas or colons instead.
- Do not use these words or phrases: {avoid}.
- Do not cite Evidence IDs in the summary; leadership doesn't need them.
- Only state facts that appear in the ticket responses. Do not add anything new.

The five ticket responses follow.
"""


def ticket_text(ticket_id, folder=OUTPUT):
    path = folder / f"{ticket_id}.md"
    if not path.exists():
        fix = "python summarize.py" if folder != OUTPUT else f"python run.py --ticket {ticket_id}"
        raise SystemExit(f"Missing {path}. Run: {fix}")
    return path.read_text().strip()


def strip_evidence_notes(text):
    """The per-ticket Evidence notes rows are gathered into one appendix instead."""
    return re.sub(r"^##\s*Evidence notes\s*$.*?(?=^#\s|\Z)", "", text, flags=re.M | re.S | re.I).rstrip()


def draft_summary(tickets, version):
    load_dotenv()
    client = Anthropic()
    body = "\n\n---\n\n".join(tickets.values())
    with client.messages.stream(
        model=MODEL, max_tokens=8000,
        messages=[{"role": "user", "content": SUMMARY_PROMPT.format(
            avoid=", ".join(AVOID), total=version["length"][0],
            per_ticket=version["length"][1], actions=version["length"][2]) + "\n\n" + body}],
    ) as stream:
        response = stream.get_final_message()
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    text = re.sub(r"\s*—\s*", ", ", text)  # belt and braces: no em dashes
    version["summary"].write_text(text + "\n")
    return text


def style_warnings(text):
    lower = text.lower()
    return [w for w in AVOID if w in lower]


def evidence_key(heading="Appendix A: Evidence key"):
    rows = []
    for sheet, df in load_evidence().items():
        prefixes = sorted({re.match(r"[A-Z]+", str(i)).group() for i in df["Evidence ID"]})
        rows.append(f"| {', '.join(prefixes)} | {sheet} | {len(df)} |")
    return "\n".join([
        f"# {heading}",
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
    parser.add_argument("--summary", action="store_true", help="Build the ~20-page summary version.")
    parser.add_argument("--new-summary", action="store_true", help="Draft a fresh executive summary.")
    args = parser.parse_args()
    v = VERSIONS["summary" if args.summary else "full"]

    tickets = {t: ticket_text(t, v["tickets"]) for t in TICKET_IDS}

    if args.new_summary or not v["summary"].exists():
        print("Drafting the executive summary...")
        summary = draft_summary(tickets, v)
    else:
        print(f"Using the saved summary: {v['summary']}")
        summary = v["summary"].read_text().strip()
    for word in style_warnings(summary):
        print(f"  Style note: the summary uses '{word}'. Consider rewording it in {v['summary'].name}.")
    words = len(summary.split())
    print(f"  Executive summary: {words} words")

    front = "\n".join([
        "---",
        f'title: "{TITLE}"',
        f'subtitle: "{SUBTITLE}"',
        f'author: "{TEAM}"',
        f'date: "{date.today():%B %Y}"',
        "---",
    ])
    ai_note = AI_NOTE.read_text().strip()
    if args.summary:
        appendices = [evidence_key("Appendix A: Evidence key"),
                      re.sub(r"^# .*$", "# Appendix B: How AI was used", ai_note, count=1, flags=re.M)]
    else:
        appendices = [evidence_key(), queries_appendix(tickets), evidence_notes_appendix(tickets), ai_note]

    if v["flow"]:
        # Tickets follow on from each other; the summary, the first ticket and each appendix
        # still start on a new page.
        parts = [front, PAGE_BREAK, summary, PAGE_BREAK,
                 "\n\n".join(strip_evidence_notes(t) for t in tickets.values()),
                 *(x for a in appendices for x in (PAGE_BREAK, a))]
    else:
        parts = [front, summary, *(strip_evidence_notes(t) for t in tickets.values()), *appendices]
    report = "\n\n".join(parts) + "\n"
    report_md = OUTPUT / f"{v['name']}.md"
    report_docx = OUTPUT / f"{v['name']}.docx"
    report_md.write_text(report)

    reference = REFERENCE_FLOW if v["flow"] else REFERENCE
    if not reference.exists():
        build_style(flow=v["flow"])
    subprocess.run(
        ["pandoc", str(report_md), "-o", str(report_docx),
         "--reference-doc", str(reference), "--toc", f"--toc-depth={v['toc_depth']}"],
        check=True,
    )
    finish(report_docx)
    print(f"Report saved: {report_docx}")
    print("When you open it in Word, click Yes to update fields so the table of contents fills in.")


if __name__ == "__main__":
    main()
