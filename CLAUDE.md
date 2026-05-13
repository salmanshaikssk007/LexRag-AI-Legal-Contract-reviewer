# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

> Briefing file for Claude Code. Read this before touching any file.

---

## What This Project Is

A production-grade AI contract reviewer built incrementally across 10 sprints.
One real application that grows smarter with every stage — not isolated demos.

The system reads contracts, flags risks, explains rights, and recommends actions.
It is governed, audited, and production-ready by the final stage.

Current stage: **sprint 2 — Basic RAG (Contract Q&A)**

---

## Commands

```bash
# Install dependencies
uv sync

# Run the prompt evaluation pipeline (current main.py)
uv run python main.py

# Start the FastAPI server (once main.py becomes the API entry point)
uv run uvicorn main:app --reload

# Run all tests
uv run pytest

# Run a single test
uv run pytest tests/test_file.py::test_name -v

# Run tests with output
uv run pytest -s
```

---

## Stack Decisions — Locked

These are decided. Do not suggest alternatives unless I explicitly ask.

| Concern | Decision | Notes |
|---|---|---|
| Package manager | `uv` | Always use uv, never pip directly |
| Backend | `FastAPI` + `uvicorn` | Async endpoints only |
| Embeddings | OpenAI `text-embedding-3-small` | Requires `OPENAI_API_KEY` and `langchain-openai` package |
| Vector DB (now) | `ChromaDB` | Local, embedded, no server needed |
| Vector DB (prod) | `Pinecone` | Swap in at sprint 3 |
| LLM API (dev) | Groq — free tier | `ENV=development` in `.env` |
| LLM API (prod) | Anthropic Claude | `ENV=production` in `.env` |
| Python version | 3.12+ | Use modern typing syntax |

---

## Model Routing — Task to Model Map

Different tasks use different models deliberately. Environment is controlled by `ENV` in `.env`. One variable switches the entire model layer.

```
ENV=development   → Groq (free, fast iteration)
ENV=production    → Anthropic (quality, demo-ready)
```

Never hardcode model names in business logic. Always resolve through `config.py`.

### Production — Anthropic (ENV=production)

| Task | Model |
|---|---|
| Document extraction / clause parsing | `claude-haiku-4-5` |
| Risk analysis / legal research / final report | `claude-sonnet-4-5` |
| Embeddings | OpenAI `text-embedding-3-small` (same in both envs) |

### Development — Groq (ENV=development)

| Task | Model |
|---|---|
| Extraction tasks | `llama-3.1-8b-instant` |
| Reasoning tasks | `llama-3.3-70b-versatile` |

### Routing Logic — config.py pattern

```python
model = ModelRegistry.get_model("development", "reasoning")
model = ModelRegistry.get_model("production", "extraction", temperature=0.3)
```

Tasks map to one of two categories: `"extraction"` (fast/cheap) or `"reasoning"` (slower/capable).
When adding new tasks, assign one of these two. Never add a third category without updating `config.py` first.

Temperature defaults live in `TASK_DEFAULTS`: `extraction = 1.0`, `reasoning = 0.0`.
Call-site `**overrides` win over these defaults. `ModelParams` (Pydantic) validates all params before the model is constructed.

---

## Architecture — What Is Actually Built

```
config.py                          # ModelRegistry — single entry point for LangChain models
main.py                            # Prompt evaluation runner (not a FastAPI server yet)
docs_generator/
    prompts.py                     # LangChain PromptTemplates (CONTRACT_GENERATION, EVAL, TEST_CASE, IDEAS)
    evals/
        prompt_eval.py             # PromptEvaluator — dataset generation + concurrent evaluation
schemas/
    contract_output.py             # ContractOutput Pydantic model (validates generated contracts)
    eval_output.py                 # EvalOutput Pydantic model (validates grader output)
    __init__.py                    # exports ContractOutput, EvalOutput
```

The `ingest/` directory does not exist yet. It is the next thing to build for sprint 2.

### How the pieces connect

`main.py` → `PromptEvaluator` (`docs_generator/evals/prompt_eval.py`) → `ModelRegistry.get_model()` (`config.py`)

`PromptEvaluator` uses two models from `ModelRegistry`:
- `extraction_model` — generates test cases and ideas (fast, cheap). Lazy-initialised on first access.
- `reasoning_model` — grades contract output (strict). Lazy-initialised on first access.

LangChain chains follow the pattern: `PROMPT_TEMPLATE | model | JsonOutputParser`.

Dataset generation and evaluation both run with `concurrent.futures.ThreadPoolExecutor` (synchronous threads, not async — LangChain sync API). `max_concurrent_tasks` controls parallelism.

`docs_generator/prompts.py` owns all prompt templates. Add new templates there, not inline.

`schemas/` validates all structured LLM output with Pydantic. Any new structured output gets a schema here.

---

## Known Bugs (fix before building further)

| Location | Issue |
|---|---|
| `schemas/contract_output.py:5` | `compnay_name` — typo, should be `company_name` |
| `main.py:35 vs 43` | `generate_dataset` writes to `docs/dataset.json` but `run_evaluation` reads from `dataset.json` — `docs/` directory does not exist, first run will crash |
| `config.py:55` | `get_model()` return type annotated as `-> dict` but returns a LangChain chat model |
| `pyproject.toml` | `langchain-openai` missing — needed for `OpenAIEmbeddings` in sprint 2 ingest |

---

## Environment Variables Expected

```env
# Environment switch — controls entire model layer
ENV=development              # development = Groq | production = Anthropic

# LLM API Keys
ANTHROPIC_API_KEY=           # needed when ENV=production
GROQ_API_KEY=                # needed when ENV=development (free at console.groq.com)

# Vector DB
CHROMA_PERSIST_DIR=./data/chroma
PINECONE_API_KEY=            # not needed until sprint 3
PINECONE_ENVIRONMENT=        # not needed until sprint 3

# Embeddings
OPENAI_API_KEY=              # needed for embeddings (text-embedding-3-small)
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

# Observability
LANGFUSE_SECRET_KEY=         # not needed until sprint 10
LANGFUSE_PUBLIC_KEY=         # not needed until sprint 10
```

---

## What We Are Building Right Now — sprint 2

**Goal:** Basic contract Q&A via RAG

The user uploads a contract PDF. The system:
1. Ingests and chunks the document
2. Generates embeddings with OpenAI `text-embedding-3-small`
3. Stores chunks in ChromaDB
4. Accepts natural language questions
5. Retrieves relevant chunks
6. Passes context to the LLM (Groq dev / Anthropic prod)
7. Returns a grounded answer

Nothing more. No agents. No risk analysis. No governance yet.

### sprint 2 Definition of Done
- [ ] PDF ingestion working
- [ ] Chunking strategy decided and implemented
- [ ] OpenAI embeddings generating correctly (`text-embedding-3-small`)
- [ ] ChromaDB storing and retrieving chunks
- [ ] FastAPI endpoint accepting question + returning answer
- [ ] Answer is grounded in the contract (not hallucinated)
- [ ] Basic tests passing

---

## Chunking Strategy — Current Decision

- Chunk size: **512 tokens**
- Overlap: **50 tokens**
- Method: **recursive character splitting** (respects paragraph and sentence boundaries)
- Metadata stored per chunk: `source_file`, `page_number`, `chunk_index`

Bad chunking = bad retrieval = hallucinations. This will be revisited in sprint 4 when we add hybrid search.

---

## Code Conventions

- Python 3.12+ syntax only — use `X | Y` union types, not `Optional[X]`
- Type hints on every function signature
- Async functions for all FastAPI endpoints and I/O operations
- Pydantic models for all request/response schemas
- All secrets and config via `.env` + `python-dotenv`. Every configurable value lives in `config.py` or `.env`

---

## Things That Will Change Later (Don't Over-Engineer Now)

| Thing | Current | Future |
|---|---|---|
| Vector DB | ChromaDB local | Pinecone hosted |
| LLM provider | Groq / Anthropic | HuggingFace per task |
| Retrieval | Basic similarity | Hybrid search + reranking |
| Input | PDF text only | Images, scans, photos |
| Architecture | Single pipeline | Multi-agent crew |
| Governance | None | Full guardrails stack |

Build the current stage cleanly. Abstractions that anticipate future changes are fine. Premature implementation is not.

---

## What I Want From You As Co-Engineer

- Question my decisions before implementing them
- If you see a better approach, say so — don't just comply
- Point out what will break in future sprints if I build something a certain way
- Suggest the next thinking step, not just the next line of code
- Keep the scope locked to the current sprint unless I explicitly say otherwise
- If I ask for something that contradicts this file, flag it

---

## sprint Progress

| sprint | Topic | Status |
|---|---|---|
| 1 | Foundations | ✅ Complete |
| 2 | Build RAG Applications: Get Started | 🔄 In Progress |
| 3 | Vector Databases for RAG | ⬜ Not started |
| 4 | Advanced RAG with Retrievers | ⬜ Not started |
| 5 | Multimodal Generative AI | ⬜ Not started |
| 6 | Fundamentals of Building AI Agents | ⬜ Not started |
| 7 | Agentic AI with LangChain and LangGraph | ⬜ Not started |
| 8 | Multi-agent: CrewAI, AutoGen, BeeAI | ⬜ Not started |
| 9 | Build AI Agents using MCP | ⬜ Not started |
| 10 | RAG and Agentic AI Capstone | ⬜ Not started |

Update status here as sprints complete.

---

*Project by Salman — AI Engineer*
