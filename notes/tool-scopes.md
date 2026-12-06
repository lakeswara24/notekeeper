# Tool scopes

Every OpenMinion tool declares its minimum scope and reversibility so
the approval policy can decide whether a call needs confirmation:

- `min_scope="READ_ONLY"` — the tool only reads. The default action
  policy allows read-only calls without a prompt.
- `min_scope="WRITE_SAFE"` — the tool writes, but the write is safe
  and reversible. This is the decorator's default.
- `idempotent=True` — calling the tool twice with the same arguments
  has the same effect as calling it once. Safe to retry.
- `dangerous=True` — marks a tool whose effects need an operator
  decision before running.

Notekeeper's only tool, `search_notes`, is `READ_ONLY` and idempotent:
it reads Markdown files under `notes/` and returns text. It never
writes, never calls the network, and never changes state, so it runs
without approval under the default policy.

Design rule used here: one custom tool, done well, beats a large
application. The tool is a plain Python function first (unit-tested
without any model) and an OpenMinion tool second (decorated at the
use site).
