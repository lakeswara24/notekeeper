# OpenMinion SDK

OpenMinion is a local-first Python runtime for tool-using AI agents.
The current public preview is version 0.1.25, Apache-2.0 licensed,
Python 3.11 or newer.

Install the release:

```text
python -m pip install "openminion==0.1.25"
```

A normal typed Python function becomes a model-callable tool with the
`@tool` decorator. An agent is created with `Agent(tools=[...])` and a
turn runs with `agent.run(prompt)`, which returns an `AgentRunResult`
with `.text`, `.session_id`, `.run_id`, and `.stats`.

Key facts:

- `Agent` creates its runtime lazily and closes it when the `with`
  block ends.
- `forced_tools=["search_notes"]` makes the first demo exercise the
  tool instead of leaving the choice to the model.
- `session_id` keeps continuity: pass the same ID to continue a
  conversation, a fresh ID for an independent user.
- Provider failures surface as `ProviderError` (with `.code` and
  `.message`); a turn that exceeds its deadline raises
  `TurnTimeoutError`.
- Pydantic models passed as `output_type=` give validated structured
  output.
- The echo provider is a deterministic bring-up path: it verifies
  configuration, storage, and the local runtime, but it does not call
  a model and cannot prove model-selected tool use.
