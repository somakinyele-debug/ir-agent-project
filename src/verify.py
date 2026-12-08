"""Citation check: confirms every evidence ID a response cites is real, and that values next to it match.

Usage:
    python -m src.verify output/INC0001001.md
"""
import re
import sys
from pathlib import Path

from src.evidence import load_evidence

ID = r"[A-Z]{1,3}\d{1,3}"
BRACKETS = re.compile(r"\[([^\[\]]+)\]")                     # [SN3] or [A1, A2] or [C001–C025]
RANGE = re.compile(rf"^({ID})\s*[-–—]\s*({ID})$")
SINGLE = re.compile(rf"^{ID}$")

# Values worth checking against the cited rows
IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
HOST = re.compile(r"\b[A-Z]{2,}(?:-[A-Z0-9]+)*-\d{2,3}\b")    # FIN-LAP-023, SRV-001, DC-01

REQUIRED_SECTIONS = [
    "Initial assessment", "Investigation", "Root cause analysis", "Containment",
    "Technical remediation", "Validation and testing", "Preventive measures", "Ticket closure",
]
REQUIRED_FIELDS = [
    "Team", "Ticket ID", "Title", "Investigation date", "Priority",
    "Affected users and systems", "Ticket status",
]


def build_index():
    """Map every evidence ID to its row, as a set of lowercase cell values."""
    index = {}
    for sheet, df in load_evidence().items():
        for _, row in df.iterrows():
            values = {str(v).strip().lower() for v in row.values}
            values |= {str(v)[11:16] for v in row.values if hasattr(v, "hour")}  # HH:MM for times
            index[str(row["Evidence ID"]).strip().upper()] = {
                "sheet": sheet, "values": values, "text": " | ".join(sorted(values)),
            }
    return index


def expand(token):
    """Turn 'C001–C003' into ['C001', 'C002', 'C003']; return a single ID as a one-item list."""
    token = token.strip().upper()
    m = RANGE.match(token)
    if m:
        (p1, n1), (p2, n2) = (re.match(r"([A-Z]+)(\d+)", x).groups() for x in m.groups())
        if p1 == p2 and int(n1) <= int(n2) and int(n2) - int(n1) <= 500:
            return [f"{p1}{i:0{len(n1)}d}" for i in range(int(n1), int(n2) + 1)]
        return [token]
    return [token] if SINGLE.match(token) else []


ID_LIST_CELL = re.compile(rf"^{ID}(\s*[-–—]\s*{ID})?(\s*[,;]\s*{ID}(\s*[-–—]\s*{ID})?)*$")
DIVIDER = re.compile(r"^\|?\s*:?-{3,}")


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def cited_ids(line, header=None):
    """Every evidence ID cited on one line: in square brackets, or, in a table row, as a cell
    holding only IDs under a column whose heading contains "Evidence"."""
    groups = BRACKETS.findall(line)
    if header and line.strip().startswith("|"):
        groups += [c for c, h in zip(_cells(line), header)
                   if "evidence" in h.lower() and ID_LIST_CELL.match(c)]
    ids = []
    for group in groups:
        for part in re.split(r"[,;]", group):
            ids += expand(part)
    return ids


def iter_citations(text):
    """Yield (line number, line, cited IDs), remembering the heading row of each table."""
    lines = text.splitlines()
    header = None
    for n, line in enumerate(lines, 1):
        is_row = line.strip().startswith("|")
        if not is_row:
            header = None
        elif n < len(lines) and DIVIDER.match(lines[n].strip()):
            header = _cells(line)          # this row is a table heading
            yield n, line, cited_ids(line)
            continue
        elif DIVIDER.match(line.strip()):
            continue
        yield n, line, cited_ids(line, header if is_row else None)


def check(text, index=None):
    index = index or build_index()
    results = {"pass": [], "check": [], "fail": []}
    seen = set()

    for n, line, ids in iter_citations(text):
        if not ids:
            continue
        real = [i for i in ids if i in index]
        for i in ids:
            if i not in index:
                results["fail"].append(f"line {n}: [{i}] does not exist in the evidence")
            elif i not in seen:
                results["pass"].append(i)
                seen.add(i)

        # Values on this line should appear in at least one of the rows it cites
        # Match inside cell text too, e.g. an address within "Forward to archive@external-mail.example"
        cited_text = " | ".join(index[i]["text"] for i in real)
        all_text = " | ".join(v["text"] for v in index.values())
        line_wo_links = re.sub(r"https?://\S+", "", line)
        for value in set(IP.findall(line_wo_links) + EMAIL.findall(line_wo_links) + HOST.findall(line)):
            v = value.lower()
            if not real or v in cited_text:
                continue
            if v in all_text:
                results["check"].append(
                    f"line {n}: '{value}' is not in the cited rows {real}. Confirm the citation"
                )
            else:
                results["check"].append(
                    f"line {n}: '{value}' appears nowhere in the evidence. Confirm it is not invented"
                )
    return results


def check_structure(text):
    """Return a list of missing headings or header fields (ticket responses only)."""
    missing = [f"section '{s}'" for s in REQUIRED_SECTIONS
               if not re.search(rf"^##\s*\d*\.?\s*{re.escape(s)}", text, re.M | re.I)]
    missing += [f"header field '{f}'" for f in REQUIRED_FIELDS
                if not re.search(rf"^\|\s*{re.escape(f)}\s*\|", text, re.M | re.I)]
    return missing


def report(path):
    text = Path(path).read_text()
    r = check(text)
    lines = [f"Citation check: {path}", ""]
    lines.append(f"PASS   {len(r['pass'])} distinct evidence IDs cited and found")
    lines += [f"CHECK  {c}" for c in r["check"]]
    lines += [f"FAIL   {f}" for f in r["fail"]]

    is_ticket = Path(path).stem.startswith("INC")
    missing = check_structure(text) if is_ticket else []
    lines += [f"FAIL   missing {m}" for m in missing]

    failed = bool(r["fail"] or missing)
    verdict = "REJECTED: fix the FAIL items" if failed else (
        "PASSED WITH CHECKS: review the CHECK items by hand" if r["check"] else "PASSED")
    lines += ["", f"Result: {verdict}"]
    out = "\n".join(lines)

    Path(path).with_name(Path(path).stem + "_verify.txt").write_text(out + "\n")
    return out, failed


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m src.verify output/INC0001001.md")
    text, failed = report(sys.argv[1])
    print(text)
    sys.exit(1 if failed else 0)
