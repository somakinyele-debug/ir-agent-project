# Phase 6: Report assembly

**Goal:** turn the five reviewed ticket responses into Word reports you can submit, present and defend.

## Deliverables

- [x] Full technical report covering all five tickets: `output/IR_Report_G01.docx`
- [x] Summary report for meetings, about 24 pages: `output/IR_Report_G01_Summary.docx`
- [x] Executive summary for each version, drafted from the reviewed tickets
- [x] Queries and commands collected in one place (full report, Appendix B)
- [x] "How AI was used" disclosure
- [ ] Final read-through of both reports, especially the executive summaries
- [ ] Final presentation and technical defense

## What gets built

| File | Purpose |
|---|---|
| `make_report.py` | Assembles the reports and converts them to Word with pandoc |
| `summarize.py` | Summary version of each ticket (about 3 pages), with checks |
| `src/report_style.py` | Word styles: Calibri, navy headings, page numbers, US Letter |
| `src/report_format.py` | Table header shading, row stripes, column sizing, code shading |
| `templates/ai_use.md` | The "How AI was used" appendix. Plain text, edit freely |

## The two reports

| | Full report | Summary report |
|---|---|---|
| Command | `python make_report.py` | `python make_report.py --summary` |
| Tickets from | `output/INC000100X.md` | `output/summary/INC000100X.md` |
| Executive summary | 500–750 words, `output/executive_summary.md` | About 400 words (1 page), `output/executive_summary_short.md` |
| Table of contents | Tickets and their sections | Tickets only |
| Layout | Each ticket starts on a new page | Tickets follow on from each other |
| Appendices | A: Evidence key, B: Queries and commands, C: Evidence notes, D: How AI was used | A: Evidence key, B: How AI was used |

## Steps

### 1. Install pandoc (once)

```bash
sudo apt install -y pandoc
```

### 2. Build the full report

```bash
python make_report.py
```

The first run drafts the executive summary (about 5 cents) and saves it. Later runs reuse it, so rebuilding is free. To change the wording, edit `output/executive_summary.md` and run the command again. Use `--new-summary` to draft a fresh one.

### 3. Build the summary report

```bash
python summarize.py              # summary version of each ticket (about $0.40)
python summarize.py --check      # re-check them for free after any edits
python make_report.py --summary
```

Each summary ticket is checked for: all eight sections and the header, real evidence IDs, no IDs that aren't in the full version, and a word budget of 1,150 (a guide, not a hard limit).

### 4. Open in Word

```bash
cd output && explorer.exe . && cd ..
```

Click **Yes** when Word asks to update fields, so the table of contents fills in.

### 5. Final review with the group

For each ticket, every group member should be able to answer:
- What happened, and what evidence proves it?
- Why this root cause and not another?
- Why this remediation order?
- How would you know the fix worked?

Check that every number in each executive summary matches the ticket sections, since the summaries are written from the tickets rather than checked against the evidence directly.

## Decisions made

- **No diagrams.** The team chose a written architecture for Ticket 5.
- **Summary length.** A 20-page target was tried; 26 pages kept the important detail. Removing forced page breaks between tickets brought it to 24 without cutting content.
- **Writing style.** The executive summary prompt bans common AI-sounding words and em dashes, and the build prints a note if any slip through.
- **AI disclosure.** Included as the last appendix in both reports.

## Done when

- [ ] Both reports reviewed by the team
- [ ] No unverified findings remain
- [ ] Every group member can defend every ticket
