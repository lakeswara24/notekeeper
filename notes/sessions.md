# Sessions and history

An `Agent` gets a new isolated session ID by default. Pass one at
construction when the whole agent should share continuity, or override
it for one call:

```python
with Agent(session_id="team-demo") as agent:
    first = agent.run("Remember that the launch color is teal.")
    second = agent.run("What is the launch color?")
```

The second turn can answer from the first turn's history because both
runs share the session. A different `session_id` starts an isolated
conversation: two users must never share a session ID by accident.

Rules of thumb:

- Use a stable session ID only when you intend to reuse history.
- Use a fresh ID for an independent user, test case, or judging run.
- When a run pauses for policy confirmation, the result carries a
  `thread_id`; route the operator's answer to the same thread, or the
  next call starts normal turn routing instead of answering.
- Session state is how this agent "keeps state through sessions":
  the notes are files on disk, and the conversation history lives in
  the runtime's session store.
