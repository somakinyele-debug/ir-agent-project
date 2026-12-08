"""The agent loop: send the task, run the tool calls Claude asks for, return the final answer."""
import json

from anthropic import Anthropic
from dotenv import load_dotenv

from src.prompts import build_system_prompt
from src.tools import TOOL_SCHEMA, query_evidence

MODEL = "claude-sonnet-5-5"
MAX_TOKENS = 32000        # room for thinking plus a full eight-section ticket response
MAX_TOOL_CALLS = 25       # cap on evidence queries per run, to limit cost and endless loops

# Claude Sonnet 5.5 list prices, USD per million tokens (check the pricing page if they change)
PRICE_INPUT, PRICE_OUTPUT = 2.00, 10.00
CACHE_WRITE, CACHE_READ = 1.25, 0.05   # multipliers on the input price


def _run_tool(params):
    """Run query_evidence, turning any unexpected crash into an error the agent can read."""
    try:
        return query_evidence(params)
    except Exception as exc:  # noqa: BLE001 - report every failure back to the agent
        return json.dumps({"error": f"Tool failed: {type(exc).__name__}: {exc}"})


def estimate_cost(usage):
    cost_in = (
        usage["input"]
        + usage["cache_write"] * CACHE_WRITE
        + usage["cache_read"] * CACHE_READ
    ) * PRICE_INPUT
    return round((cost_in + usage["output"] * PRICE_OUTPUT) / 1_000_000, 4)


def run_agent(task, log=print, client=None):
    """Run one investigation. Returns the final text plus a record of every tool call and token used."""
    load_dotenv()
    client = client or Anthropic()
    # The system prompt is cached, so repeat turns in the loop cost much less.
    system = [{"type": "text", "text": build_system_prompt(), "cache_control": {"type": "ephemeral"}}]
    messages = [{"role": "user", "content": task}]
    usage = {"input": 0, "output": 0, "cache_write": 0, "cache_read": 0}
    transcript, tool_calls = [], 0

    while True:
        # Streaming is required by the SDK for large responses; we just wait for the full message.
        with client.messages.stream(
            model=MODEL, max_tokens=MAX_TOKENS, system=system,
            tools=[TOOL_SCHEMA], messages=messages,
        ) as stream:
            response = stream.get_final_message()
        u = response.usage
        usage["input"] += u.input_tokens
        usage["output"] += u.output_tokens
        usage["cache_write"] += getattr(u, "cache_creation_input_tokens", 0) or 0
        usage["cache_read"] += getattr(u, "cache_read_input_tokens", 0) or 0

        # Keep Claude's whole reply (including any thinking) so the conversation stays valid.
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            text = "".join(block.text for block in response.content if block.type == "text")
            return {
                "text": text,
                "stop_reason": response.stop_reason,
                "tool_calls": tool_calls,
                "usage": usage,
                "cost_usd": estimate_cost(usage),
                "transcript": transcript,
            }

        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            tool_calls += 1
            if tool_calls > MAX_TOOL_CALLS:
                output = json.dumps({"error": (
                    "Tool call limit reached. Write your final answer now using the evidence "
                    "already gathered, and list what remains unverified as Evidence gaps."
                )})
            else:
                output = _run_tool(block.input)
            log(f"  [tool {tool_calls}] {json.dumps(block.input)[:150]}")
            transcript.append({"call": tool_calls, "input": block.input, "output": output})
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})

        messages.append({"role": "user", "content": results})
