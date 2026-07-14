# Smart Fridge Agent (Open-Source Prototype)

An open-source re-architecture of a Bespoke-AI-style refrigerator conversational agent.
Same tool-use / orchestration patterns, zero proprietary components — every Samsung
in-house service is swapped for an open equivalent so the whole thing can run on a
laptop with no vendor accounts.

## Flow being demonstrated

```
user message
   -> inventory check
   -> recipe RAG
   -> timing reasoning
   -> reminder creation
   -> shopping list update
   -> guardrail check (grounding validation)
   -> response
```

This mirrors the original conversational chain: **inventory → recipe RAG → timing
reasoning → reminder → shopping list.**

## Component mapping

| Original (Samsung in-house) | This prototype (open source) |
|---|---|
| Bixby LLM (Gauss2 + Gemini) | Local models via **Ollama** (Llama 3.x / Mistral) as primary, optional OpenAI/Anthropic-compatible endpoint as cloud fallback |
| Google Gemini Vision | Swap-in slot for an open VLM (Qwen2-VL / LLaVA) — see `app/llm_router.py`, task_type="vision" |
| Perplexity web search | `app/tools/web_research.py` — SearxNG (self-hosted metasearch) client, mocked if not configured |
| SmartThings Cloud | `app/tools/device_control.py` — Home Assistant REST API client |
| Knox Matrix Trust Chain | `app/guardrails.py` grounding check today; production slot for Open Policy Agent (OPA) tool-call authorization |
| LangGraph state machine | Unchanged — already open source (`app/graph.py`) |
| RAG (Chroma + BGE-M3) | Unchanged — Chroma + `sentence-transformers` (BAAI/bge-m3 or bge-small) |
| Eval harness | Slot for RAGAS (not wired up in this prototype pass) |

## Multi-LLM orchestration + circuit breakers

`app/llm_router.py` implements:
- A priority-ordered chain of models **per task type** (chat, reasoning, vision, tool-routing)
- A `CircuitBreaker` per model: opens after N consecutive failures, half-opens after a
  cooldown window, and closes again on a successful call
- Automatic fallback to the next model in the chain on timeout / error / open circuit

This is the open-source analog of "Bixby LLM with Gemini fallback" — same pattern,
different models underneath.

## Running it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Local model (recommended default):
# install Ollama (https://ollama.com), then:
ollama pull llama3.2

cp .env.example .env   # edit if you want a cloud fallback key

uvicorn app.main:app --reload --port 8000
```

Then:
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What can I cook for dinner tonight with what I have?"}'
```

Or open **http://localhost:8000/** in a browser for the chat UI — a kitchen-display-style
interface showing the conversation alongside a live view of which LangGraph nodes fired
(inventory → recipe RAG → timing → reminder → shopping list → guardrail), the current
reminder, shopping list, and grounding check result for the last turn.

If Ollama isn't running, the router falls back to the configured cloud model, and if
neither is available it falls back to a deterministic mock responder so the graph
still runs end-to-end for demo purposes.

## What's stubbed vs. real in this pass

- **Real**: LangGraph state machine, tool schemas, circuit-breaker LLM router, Chroma
  RAG over a small recipe corpus, FastAPI service.
- **Mocked (clearly marked in code)**: fridge inventory (JSON file instead of
  SmartThings device state), Home Assistant device control (works if you point it at
  a real HA instance, otherwise logs + returns a mock ack), SearxNG web research
  (same — works if configured, otherwise mocked).

## Next build steps (not yet built)

1. Simple chat UI (React) hitting `/chat`
2. Wire a real SearxNG instance + Home Assistant instance for end-to-end device control
3. RAGAS eval harness against a labeled query set
4. OPA policy layer in front of tool execution
