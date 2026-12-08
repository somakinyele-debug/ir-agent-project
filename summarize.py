"""Summarise each full ticket response to about three pages for the summary version of the report.

Usage:
    python summarize.py                   # summarise all five tickets
    python summarize.py INC0001005        # summarise one ticket
    python summarize.py --check           # re-check the saved summary tickets (no API cost)

Reads:  output/INC000100X.md            (the full, reviewed responses)
Writes: output/summary/INC000100X.md    (the summary versions, plus a check report for each)
"""
import re
import sys
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

from src.agent import MODEL, PRICE_INPUT, PRICE_OUTPUT
from src.prompts import TICKET_IDS
from src.verify import check, check_structure, iter_citations, build_index

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
SUMMARY = OUTPUT / "summary"
MAX_WORDS = 1150   # about three pages with tables and one or two code blocks

SUMMARY_PROMPT = """You are summarising a security incident ticket response for the summary version
of a report. The reader is a technical reviewer with limited time. Rewrite the response below so it
fits on about three pages: no more than {max_words} words in total, including tables and code.

Keep, exactly as they are:
- The title line and the header table (all seven fields).
- The eight numbered sections with the same headings:
  1. Initial assessment, 2. Investigation, 3. Root cause analysis, 4. Containment,
  5. Technical remediation, 6. Validation and testing, 7. Preventive measures, 8. Ticket closure.

Keep, in shorter form:
- A clear answer to every one of the ticket's required tasks (listed below).
- The most important findings with their Evidence IDs in square brackets, e.g. [S3].
- The Observed / Hypothesis / Evidence gap labels on findings, and Proposed / Completed on actions.
- A short timeline table of the key events only.
- The one or two most important queries or commands, still marked untested.
- The closure criteria.

Cut:
- Repetition, background explanation, secondary queries and minor findings.
- The "Evidence notes" section.

Rules:
- Use only facts, IDs, numbers and names that appear in the response below. Add nothing new.
- Keep citation ranges exactly as written; do not merge or extend them.
- Plain, direct sentences. Use bullet lists where they save space. No em dashes.
- Output only the summarised Markdown, starting with the "# " title line.

Required tasks for this ticket:
{tasks}

Full response:
{text}
"""


def required_tasks(ticket_id):
    """The 'Required tasks' lines from the brief, so the summary version still answers each one."""
    from src.prompts import get_ticket
    lines = get_ticket(ticket_id).splitlines()
    start = next((i for i, l in enumerate(lines) if l.lower().startswith("required tasks")), None)
    return "\n".join(lines[start + 1:]) if start is not None else "(see ticket)"


def summarize(client, ticket_id):
    full = (OUTPUT / f"{ticket_id}.md").read_text()
    prompt = SUMMARY_PROMPT.format(max_words=MAX_WORDS, tasks=required_tasks(ticket_id), text=full)
    with client.messages.stream(
        model=MODEL, max_tokens=16000, messages=[{"role": "user", "content": prompt}],
    ) as stream:
        response = stream.get_final_message()
    if response.stop_reason == "max_tokens":
        print("  WARNING: the response was cut off before it finished. Re-run this ticket.")
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    if (m := re.search(r"^# ", text, re.M)):
        text = text[m.start():]
    text = re.sub(r"\s*—\s*", ", ", text)
    cost = (response.usage.input_tokens * PRICE_INPUT + response.usage.output_tokens * PRICE_OUTPUT) / 1e6
    return full, text + "\n", cost


def ids_in(text):
    return {i for _, _, ids in iter_citations(text) for i in ids}


def count_words(text):
    """Real words only: table pipes, divider dashes and Markdown symbols are not counted."""
    return sum(1 for token in text.split() if re.search(r"[A-Za-z0-9]", token))


def review(ticket_id, full, short, index):
    """Run all checks on a summary ticket. Returns (report text, failed)."""
    r = check(short, index)
    missing = check_structure(short)
    new_ids = sorted(ids_in(short) - ids_in(full))
    words = count_words(short)

    lines = [f"Summary check: {ticket_id}", ""]
    lines.append(f"Words  {words} (budget {MAX_WORDS}){'  OVER BUDGET' if words > MAX_WORDS else ''}")
    lines.append(f"PASS   {len(r['pass'])} distinct evidence IDs cited and found")
    lines += [f"CHECK  {c}" for c in r["check"]]
    lines += [f"FAIL   {f}" for f in r["fail"]]
    lines += [f"FAIL   missing {m}" for m in missing]
    lines += [f"FAIL   [{i}] is cited in the summary version but not in the full version" for i in new_ids]

    failed = bool(r["fail"] or missing or new_ids)
    verdict = "REJECTED: fix the FAIL items" if failed else (
        "PASSED WITH NOTES: review CHECK or budget items" if (r["check"] or words > MAX_WORDS) else "PASSED")
    lines += ["", f"Result: {verdict}"]
    return "\n".join(lines), failed


def main():
    args = sys.argv[1:]
    check_only = "--check" in args
    tickets = [a for a in args if a != "--check"] or TICKET_IDS
    for t in tickets:
        if t not in TICKET_IDS:
            sys.exit(f"Unknown ticket {t}. Choose from {TICKET_IDS}")
        if not (OUTPUT / f"{t}.md").exists():
            sys.exit(f"Missing output/{t}.md. Run: python run.py --ticket {t}")

    index = build_index()
    if check_only:
        for t in tickets:
            short_path = SUMMARY / f"{t}.md"
            if not short_path.exists():
                print(f"=== {t}: no summary version yet")
                continue
            report_text, _ = review(t, (OUTPUT / f"{t}.md").read_text(), short_path.read_text(), index)
            (SUMMARY / f"{t}_check.txt").write_text(report_text + "\n")
            print(f"=== {t}")
            print("\n".join(l for l in report_text.splitlines()[2:] if l.strip()))
        return

    load_dotenv()
    client = Anthropic()
    SUMMARY.mkdir(parents=True, exist_ok=True)
    total = 0.0
    for t in tickets:
        print(f"=== {t}: summarising...")
        full, short, cost = summarize(client, t)
        total += cost
        (SUMMARY / f"{t}.md").write_text(short)
        report_text, _ = review(t, full, short, index)
        (SUMMARY / f"{t}_check.txt").write_text(report_text + "\n")
        print("\n".join(l for l in report_text.splitlines()[2:] if l.strip()))
        print(f"Cost: ${cost:.4f}")
    print(f"\nSummary tickets saved in {SUMMARY}  |  Total cost: ${total:.4f}")


if __name__ == "__main__":
    main()
