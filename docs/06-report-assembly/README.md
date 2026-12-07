# Phase 6: Report assembly

**Goal:** turn the five reviewed ticket responses into a final report you can submit, present, and defend.

## Deliverables

- [ ] Technical investigation report covering all five tickets
- [ ] Practical evidence: commands and queries, with explanations
- [ ] Security architecture diagrams where applicable
- [ ] Executive summary of risks, findings, and recommendations
- [ ] Final presentation and technical defense

## Steps

### 1. Combine the ticket responses

Merge the five reviewed responses into one report, in ticket order, keeping each ticket's header and eight sections intact.

### 2. Write the executive summary

One to two pages for leadership, in plain language:
- The overall risk picture across all five tickets
- The most serious findings
- Top recommendations, in priority order
- What was completed vs. what is proposed

### 3. Add diagrams

| Ticket | Suggested diagram |
|---|---|
| Phishing / identity compromise | Attack timeline: email → click → credential entry → sign-in → mailbox rule |
| Ransomware / lateral movement | Spread path across endpoints, servers, and accounts |
| Endpoint compliance | Zero Trust device access flow (Intune compliance → Conditional Access) |
| Vulnerabilities / privileged access | Risk prioritization matrix |
| Azure misconfiguration | Current vs. secure target architecture (identity, network, workload, governance) |

### 4. Add practical evidence

- Screenshots from your training environment
- Commands and queries that were run, with their results
- A clear label on everything: **Completed** or **Proposed**

### 5. Final review with the group

For each ticket, every group member should be able to answer:
- What happened, and what evidence proves it?
- Why this root cause and not another?
- Why this remediation order?
- How would you know the fix worked?

## How AI was used

Include a short, honest section explaining that an AI agent assisted with evidence analysis and drafting, and that every finding was verified by the team against the evidence. Follow your course's rules on AI use.

## Done when

- [ ] Report is complete and follows the required structure
- [ ] No unverified findings remain
- [ ] Every group member can defend every ticket
