"""Notekeeper — a local knowledge assistant on OpenMinion 0.1.25.

Ask questions about the Markdown notes in ``notes/``. The agent has
one custom tool, ``search_notes`` (READ_ONLY, idempotent), and keeps
conversation state in one OpenMinion session.

Usage:

    python app.py "What is the Cortensor Hackathon #5 prize split?"
    python app.py                       # interactive REPL
    python app.py "question" --agent notekeeper-local   # Ollama, no key
    python app.py "question" --agent notekeeper-openai  # needs OPENAI_API_KEY
    python app.py "question" --direct   # call search_notes directly, no model

The default agent (``notekeeper``) uses the echo provider, so the demo
runs with no key and no model. Echo verifies wiring and sessions, but
it never calls tools — see README.md for the honest limits and the
commands for a real model turn.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "agents.json"

INSTRUCTIONS = (
    "You are Notekeeper, a local knowledge assistant. "
    "Answer from the local Markdown notes using search_notes whenever "
    "the answer might be in them. Quote the note file name. "
    "If nothing matches, say so plainly instead of guessing."
)


def load_provider(agent_id: str) -> str:
    """Read the provider name for an agent profile from agents.json."""
    try:
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return str(config["agents"][agent_id]["provider"])
    except Exception:
        return "unknown"


def run_turn(agent, prompt: str, timeout_seconds: float) -> None:
    """Run one turn and print the reply plus run facts."""
    from openminion import ProviderError, TurnTimeoutError

    try:
        result = agent.run(prompt, timeout_seconds=timeout_seconds)
    except ProviderError as exc:
        print(f"provider failed: {exc.code}: {exc.message}")
        return
    except TurnTimeoutError as exc:
        print(f"turn timed out: {exc}")
        return
    print(result.text)
    stats = getattr(result, "stats", {}) or {}
    print(
        f"[session={result.session_id} run={result.run_id} "
        f"tool_calls={stats.get('tool_calls', '?')} "
        f"llm_calls={stats.get('llm_calls', '?')}]"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Notekeeper — local notes assistant.")
    parser.add_argument("question", nargs="*", help="One question to answer, or none for the REPL.")
    parser.add_argument("--agent", default="notekeeper", help="Agent profile from agents.json (default: notekeeper).")
    parser.add_argument("--session", default=None, help="Session ID for continuity (default: fresh ID).")
    parser.add_argument("--direct", action="store_true", help="Call search_notes directly, without a model.")
    parser.add_argument("--force-tool", action="store_true", help="Force search_notes on every turn.")
    parser.add_argument("--timeout", type=float, default=120.0, help="Per-turn timeout in seconds (default: 120).")
    args = parser.parse_args(argv)

    if args.direct:
        from notekeeper import search_notes_raw

        question = " ".join(args.question).strip()
        if not question:
            print("usage: python app.py 'your question' --direct")
            return 2
        print(search_notes_raw(question))
        return 0

    from openminion import Agent

    from notekeeper import as_openminion_tool

    provider = load_provider(args.agent)
    print(f"[notekeeper] agent={args.agent} provider={provider} config={CONFIG_PATH.name}")
    if provider == "echo":
        print("[notekeeper] echo provider: no model, no tool calls — wiring and session check only.")

    session_id = args.session or f"notekeeper-{uuid.uuid4().hex[:8]}"
    forced = ["search_notes"] if args.force_tool else None
    with Agent(
        agent_id=args.agent,
        config_path=str(CONFIG_PATH),
        instructions=INSTRUCTIONS,
        tools=[as_openminion_tool()],
        forced_tools=forced,
        session_id=session_id,
    ) as agent:
        question = " ".join(args.question).strip()
        if question:
            run_turn(agent, question, args.timeout)
            return 0
        print("Notekeeper REPL — ask about the notes. Empty line or 'quit' exits.")
        print(f"Session: {session_id} (reuse it with --session to continue later)")
        while True:
            try:
                prompt = input("you> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nbye.")
                return 0
            if not prompt or prompt.lower() in {"quit", "exit"}:
                print("bye.")
                return 0
            run_turn(agent, prompt, args.timeout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
