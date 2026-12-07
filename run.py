"""Run the agent on a test question or a full ticket.

Examples:
    python run.py --question "How many users received the phishing email?"
    python run.py --ticket INC0001001
"""
import argparse
import json
from datetime import datetime
from pathlib import Path

from src.agent import run_agent
from src.prompts import TICKET_IDS, build_ticket_message

OUTPUT = Path(__file__).resolve().parent / "output"


def save_log(name, result):
    """Keep every run's tool calls and token usage for review and troubleshooting."""
    logs = OUTPUT / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    path = logs / f"{datetime.now():%Y%m%d-%H%M%S}_{name}.json"
    path.write_text(json.dumps(result, indent=2, default=str))
    return path


def main():
    parser = argparse.ArgumentParser(description="Run the IR investigation agent.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--question", help="A short test question about the evidence.")
    group.add_argument("--ticket", choices=TICKET_IDS, help="A ticket to investigate in full.")
    args = parser.parse_args()

    if args.question:
        name = "question"
        task = (
            "This is a short test question, not a ticket. Answer briefly in plain language, "
            "cite Evidence IDs, and do not use the ticket response format.\n\n" + args.question
        )
    else:
        name = args.ticket
        task = build_ticket_message(args.ticket)

    print(f"Running agent ({name})...")
    result = run_agent(task)

    print("\n" + "=" * 70 + "\n" + result["text"] + "\n" + "=" * 70)
    if args.ticket:
        out = OUTPUT / f"{args.ticket}.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(result["text"])
        print(f"Response saved: {out}")

    log_path = save_log(name, result)
    u = result["usage"]
    print(
        f"Tool calls: {result['tool_calls']} | Stop reason: {result['stop_reason']} | "
        f"Tokens in/out: {u['input'] + u['cache_write'] + u['cache_read']:,}/{u['output']:,} | "
        f"Estimated cost: ${result['cost_usd']}"
    )
    print(f"Run log saved: {log_path}")


if __name__ == "__main__":
    main()
