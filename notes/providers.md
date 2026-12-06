# Providers

OpenMinion separates agent behavior from model-provider configuration.
An agent profile selects a provider; the provider block stores the
model, endpoint, and credential lookup. Run
`openminion setup --list-providers` for the exact list in the installed
version. Version 0.1.25 includes these presets:

- OpenAI (`openai`, model `gpt-4.1-mini`, key `OPENAI_API_KEY`)
- Anthropic (`anthropic`, model `claude-sonnet-5`, key `ANTHROPIC_API_KEY`)
- OpenRouter (`openrouter`, model `openai/gpt-4.1-mini`, key `OPENROUTER_API_KEY`)
- Ollama (`ollama`, model `llama3.1`, no key, local endpoint
  `http://127.0.0.1:11434`) — the model must exist in Ollama
- Cerebras (`cerebras`, model `gpt-oss-120b`, key `CEREBRAS_API_KEY`)
- Groq (`groq`, model `llama-3.3-70b-versatile`, key `GROQ_API_KEY`)
- MiniMax, Kimi, Mistral, xAI, Together AI (keyed, OpenAI-compatible)
- Cortensor Portal (`cortensor-portal`, model `oss-20b`, key
  `CORTENSOR_API_KEY`, endpoint `https://api.cortensor.app/v1`) —
  experimental, can be slow or unstable, no automatic retry
- Cortensor Router (`cortensor-router`, model `gpt-oss-20b`, key
  `CORTENSOR_API_KEY`, endpoint `http://127.0.0.1:8080/api/v2/completions`)
- Echo (`echo`) — deterministic bring-up provider, no model, no key

Which providers can I use without an API key? Only two: echo, which
never calls a model, and Ollama, which runs a local model on your own
machine. Every hosted provider needs its key in an environment
variable, never in source files.

For another compatible endpoint, use `custom-openai-compatible` or
`custom-anthropic-compatible` with an explicit base URL and model.
