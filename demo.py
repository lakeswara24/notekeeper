"""Scripted Notekeeper demo: three turns in one session.

Turn 1 asks a fact that lives in the notes (prize split).
Turn 2 asks a fact that lives in the notes (key-free providers).
Turn 3 asks what the first question was — answerable only from
session history, which proves the session keeps state.

Run with no key and no model (default agent uses the echo provider):

    python demo.py

Echo replies are echoes: the provider never calls a model and never
invokes tools, so the model turns below show wiring and session
continuity, not model answers. The second half of the demo calls
``search_notes`` directly and prints real note matches, which proves
the tool itself works. For a real model-selected tool call, run the
same script with a real provider, e.g.:

    python demo.py --agent notekeeper-local    # Ollama, llama3.1, no key
    python demo.py --agent notekeeper-openai   # needs OPENAI_API_KEY
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("NOTEKEEPER_DEBUG", "1")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

TURNS = [
    "What is the Cortensor Hackathon #5 prize split?",
    "Which providers can I use without an API key?",
    "What was the first question I asked in this session?",
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Notekeeper scripted demo.")
    parser.add_argument("--agent", default="notekeeper", help="Agent profile from agents.json (default: notekeeper).")
    parser.add_argument("--timeout", type=float, default=120.0, help="Per-turn timeout in seconds (default: 120).")
    args = parser.parse_args()

    from openminion import Agent, ProviderError, TurnTimeoutError

    from app import CONFIG_PATH, INSTRUCTIONS, load_provider
    from notekeeper import as_openminion_tool, search_notes_raw

    provider = load_provider(args.agent)
    print("=== Notekeeper demo ===")
    print(f"agent={args.agent} provider={provider} session=notekeeper-demo")
    if provider == "echo":
        print("NOTE: echo provider — replies below are echoes, not model")
        print("answers, and tool_calls will stay 0 (echo never invokes")
        print("tools, even forced ones). The direct-tool section after")
        print("the turns proves the tool itself works.")
    print()

    with Agent(
        agent_id=args.agent,
        config_path=str(CONFIG_PATH),
        instructions=INSTRUCTIONS,
        tools=[as_openminion_tool()],
        forced_tools=["search_notes"],
        session_id="notekeeper-demo",
    ) as agent:
        for i, prompt in enumerate(TURNS, 1):
            print(f"--- turn {i}: {prompt}")
            try:
                result = agent.run(prompt, timeout_seconds=args.timeout)
            except ProviderError as exc:
                print(f"provider failed: {exc.code}: {exc.message}")
                continue
            except TurnTimeoutError as exc:
                print(f"turn timed out: {exc}")
                continue
            print(f"reply: {result.text}")
            stats = getattr(result, "stats", {}) or {}
            print(
                f"[session={result.session_id} run={result.run_id} "
                f"tool_calls={stats.get('tool_calls', '?')} "
                f"llm_calls={stats.get('llm_calls', '?')}]"
            )
            print()

    print("=== Direct tool calls (no model) ===")
    for prompt in TURNS[:2]:
        print(f"--- search_notes({prompt!r})")
        print(search_notes_raw(prompt))
        print()
    print("Demo done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
