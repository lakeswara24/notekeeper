# Notekeeper — a local knowledge assistant on OpenMinion

A small working agent built with the **OpenMinion 0.1.25 Python SDK**
for **Cortensor Hackathon #5** on DoraHacks
([hackathon page](https://dorahacks.io/hackathon/2418/detail)).
It answers questions over a small set of local Markdown notes using
one custom tool, and keeps conversation state in one OpenMinion
session.

## Objective

Build one small, reliable agent — not a large application — that
solves a real, narrow task: *answer questions from your own notes
without sending them anywhere*. Everything runs locally: the notes
are files on disk, the search is plain Python, and the default
provider needs no key and no model.

## Architecture

```text
$ python demo.py            $ python app.py "question"
        |                           |
        v                           v
   Agent (openminion 0.1.25, config_path=agents.json)
        |  session_id="notekeeper-demo" (demo) / fresh or --session (app)
        |  tools=[search_notes]  forced_tools=["search_notes"] (demo)
        v
   search_notes(query, top_k=3)   @tool(min_scope="READ_ONLY", idempotent=True)
        |  keyword search: title hits x3, body hits x1, stopwords ignored,
        |  title tokens excluded from passage scoring, ties by file name
        v
   notes/*.md                     5 notes, ~6 KB total
        openminion-sdk.md         SDK facts (install, Agent, sessions, errors)
        cortensor-hackathon.md    Hackathon #5 facts (prizes, deadline, rules)
        providers.md              provider presets and key requirements
        sessions.md               session / thread continuity rules
        tool-scopes.md            READ_ONLY, idempotent, approval policy

   State: OpenMinion session store (conversation history) + notes on disk.
   The tool itself is stateless and deterministic.
```

Files:

| File | What it is |
| --- | --- |
| `app.py` | CLI: one-shot question, interactive REPL, `--direct`, `--agent`, `--session`, `--force-tool` |
| `demo.py` | Scripted 3-turn demo in one session + direct tool calls |
| `notekeeper.py` | The `search_notes` tool (pure Python; decorated at the use site) |
| `notes/*.md` | The knowledge base the agent answers from |
| `test_notekeeper.py` | 7 unit tests for the search logic (no model, no network) |
| `agents.json` | Shipped config: `notekeeper` (echo), `notekeeper-local` (Ollama), `notekeeper-openai` (OpenAI) |
| `requirements.txt` | `openminion==0.1.25` |

## Requirements

- Python 3.11+ (tested on 3.12.3)
- `openminion==0.1.25`
- No API key and no model for the default demo. A real model turn
  needs Ollama running locally **or** a provider key (see below).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -c "from openminion import Agent, ProviderError, TurnTimeoutError, tool; print('SDK 0.1.25 ready')"
```

The app uses the shipped `agents.json` via `config_path`, so no
`openminion setup` is needed for the default demo. To validate the
shipped config shape yourself:

```bash
cp agents.json /tmp/agents-check.json
OPENMINION_HOME=/tmp/om-home OPENMINION_CONFIG_PATH=/tmp/agents-check.json \
  openminion doctor --check-turn
```

## Demo

```bash
# 1. The tool logic, no model involved (7 tests, <1 s)
python -m unittest test_notekeeper.py -v

# 2. The tool directly, no model
python app.py "What is the Cortensor Hackathon prize split?" --direct

# 3. The scripted demo: 3 turns in one session, then direct tool calls
python demo.py

# 4. One question through the agent
python app.py "Which providers can I use without an API key?" --force-tool

# 5. Interactive REPL (one Agent, one session for the whole loop)
python app.py
```

Expected output of step 2 (real output, 6 Dec 2026):

```text
[cortensor-hackathon.md] Cortensor Hackathon #5
Prize pool: $1,150 in $COR tokens across five places. | - 1st place: $500 in $COR | - 2nd place: $300 in $COR
```

Expected output of step 3: three echo turns (`tool_calls=0`,
see Findings) followed by direct tool calls that return the real
note matches, e.g. the providers note answering "Only two: echo …
and Ollama …".

## Providers

| Agent profile | Provider | Model | Key needed? |
| --- | --- | --- | --- |
| `notekeeper` (default) | echo | — | No. Deterministic, no model. |
| `notekeeper-local` | Ollama | `llama3.1` | No. Needs Ollama running at `http://127.0.0.1:11434` with the model pulled (`ollama pull llama3.1`). |
| `notekeeper-openai` | OpenAI | `gpt-4.1-mini` | Yes: `OPENAI_API_KEY` in the environment. |

Switch profiles with `--agent`:

```bash
python demo.py --agent notekeeper-local
python app.py "question" --agent notekeeper-openai
```

Any other OpenMinion 0.1.25 preset (Anthropic, OpenRouter, Groq,
Cerebras, Cortensor Portal/Router, …) works the same way: add a
profile to `agents.json` and pass `--agent <name>`. Keys always come
from environment variables, never from source files — `agents.json`
contains only `api_key_env` names.

## Findings

Honest notes from building this on 6 December 2026. Every item below
was observed, not assumed.

### What worked

- **Install is clean.** `pip install "openminion==0.1.25"` on Python
  3.12.3 resolves and installs first try (~90 s). The documented
  import check (`from openminion import Agent, ProviderError,
  TurnTimeoutError, tool`) passes.
- **Echo provider is a real wiring check.** `openminion config init
  --provider echo` + `openminion run "hello"` works, and
  `openminion doctor --check-turn` passes against the shipped
  `agents.json` (0 critical, 1 generic warning about untrusted
  content boundaries; "No inline provider API secrets detected in
  config").
- **The tool is genuinely useful without a model.** Keyword search
  with title weighting returns the right note first for every test
  question, and the direct-call path (`--direct`) answers both demo
  questions correctly from the notes.
- **Sessions behave as documented.** All three demo turns share
  `session=notekeeper-demo`; the runtime keeps the history, and a
  fresh session ID isolates a new conversation.
- **Errors fail loudly and gracefully.** A missing Ollama server
  surfaces as `ProviderError` with a readable message, caught and
  printed by `app.py` instead of a traceback.

### What broke

- **Echo never invokes tools — even forced ones.** `forced_tools=
  ["search_notes"]` with the echo provider returns the prompt echoed
  back with `tool_calls=0` (verified twice, including the SDK's own
  `lookup_order` quickstart pattern). The docs say echo "cannot
  prove model-selected tool use"; in practice it proves *no* tool
  use at all. Consequence: the key-free demo can only prove wiring,
  sessions, and the tool's own logic — a model-selected tool call
  still needs a real model. The demo prints this limitation instead
  of hiding it.
- **The Ollama adapter breaks on this VM's proxy environment.**
  With the machine's default proxy variables, any Ollama turn fails
  with `ProviderError: ... (InvalidURL: Invalid port: ':1]')`. Root
  cause, found by bisecting the environment: `httpx` (used by the
  SDK's transport client) chokes on the bracketed IPv6 entries in
  the default `no_proxy` list (`[::1]`, `[fd8b:...]`). Workaround
  that fixes it: `no_proxy=NO_PROXY=127.0.0.1,localhost` (or unset
  the proxy variables) — the adapter then reaches
  `http://127.0.0.1:11434` and fails cleanly with
  `[Errno 111] Connection refused` when no server is running. This
  also affects the SDK-generated config, not just the shipped one,
  so it is an SDK/environment interaction, not a config mistake.
  A minimal `providers.ollama: {"model": "llama3.1"}` block was also
  not enough on its own: the shipped config now carries the full
  block (`base_url`, `tool_call_strategy: fallback`, timeouts) taken
  from `openminion setup --provider ollama`.
- **`openminion run` with a setup-generated config hits a session
  ownership error** (`Session 'cli-run' belongs to target
  'api-user', not 'cli-user'`). Unrelated to the agent code; the
  SDK path (`Agent(...)`) does not hit it.
- **No key-free hosted model was available.** Pollinations'
  free tier (the only no-key OpenAI-compatible endpoint tried) was
  exhausted for this shared IP ("Free limit reached: 100 replies a
  day per IP"). Groq/Cerebras/OpenRouter free tiers all need an API
  key, and no key was available for this build.
- **A local model turn was not possible on this machine.** Ollama
  is not installed, and the VM has ~0.5 GB RAM free — far below what
  even a small tool-capable local model needs. So the
  `notekeeper-local` profile is config-verified (it reaches the
  endpoint) but its model turn is unverified here.
- **Cold import is slow.** `import openminion` takes ~10 s on first
  run in a fresh process; each demo turn adds ~2–3 s of runtime
  overhead even on echo. Fine for a demo, worth knowing for a CLI.

### What should improve

- **Echo should be able to exercise a tool.** A deterministic
  "echo + tool" mode — echo replies *and* executes forced tools —
  would let key-free demos prove tool calling end to end. Today the
  only key-free proof is the direct-call path.
- **The transport client should not inherit the process proxy
  environment for localhost providers.** Localhost endpoints should
  bypass proxies by default instead of failing on `no_proxy`
  parsing.
- **Snippet ranking is keyword-only.** It works for these notes
  (title weighting + stopword filtering + passage context), but it
  cannot rank a line like `- 1st place: $500 in $COR` for the query
  "prize split" — it only surfaces because the "Prize pool:" line
  above it matches. A tiny embedding or synonym map would fix this
  properly; it was out of scope for a 5-note demo.
- **A first-run model turn needs a documented free path.** The
  README's Ollama path is the honest one, but reviewers without
  Ollama still need a key. A hosted free-tier note (e.g. Groq's free
  tier with `GROQ_API_KEY`) belongs in the setup docs.

## How this maps to the judging criteria

- **Working Agent** — runs locally, uses OpenMinion 0.1.25, one
  custom tool (`search_notes`, READ_ONLY + idempotent), keeps state
  in sessions. Verified: unit tests, direct calls, echo demo,
  doctor check.
- **Clarity of Design** — one tool, one job; the architecture
  section above is the whole design.
- **Completeness of README** — setup, demo steps, provider table,
  findings, and contribution guidelines are all in this file.
- **Reproducibility** — pinned `openminion==0.1.25`, shipped
  `agents.json`, no key needed for the default demo; every command
  above was run verbatim during the build.
- **Findings and Feedback Quality** — see Findings; the two
  substantive bugs (echo never calls tools; proxy env breaks the
  Ollama adapter) are documented with reproduction steps and
  workarounds.

## Contributing

- Keep the agent small: one custom tool, one narrow task. A new
  capability should be a new tool with its own tests, not a bigger
  `app.py`.
- Tools are plain Python functions first (testable without a model)
  and OpenMinion tools second (decorated at the use site with an
  explicit `min_scope` and `idempotent` flag). Never add a tool that
  writes, calls the network, or needs a secret without saying so in
  the README and in the tool's docstring.
- Notes are facts with a source: only add statements you verified
  against the linked docs or the hackathon page, and date them.
- Never commit secrets, credentials, or private keys. Provider keys
  go in environment variables; `agents.json` holds only
  `api_key_env` names.
- Run `python -m unittest test_notekeeper.py` and `python demo.py`
  before every pull request, and paste the output in the PR
  description.

## License

MIT — see `LICENSE`.
