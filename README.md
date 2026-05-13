# LexRAG — AI Contract Reviewer

A production-grade contract intelligence system built incrementally across 10 courses. One real application — not isolated demos — that grows from a basic RAG pipeline into a fully governed, multi-agent platform.

**Current stage:** Course 2 — Basic RAG (Contract Q&A)

---

## What It Does

Upload a contract. The system ingests, chunks, and embeds it. Ask natural language questions. Get answers grounded in the actual document text.

By Course 10: autonomous risk classification, multi-agent legal analysis, MCP-connected real-world actions (email your lawyer, save to Drive, set calendar reminders), and a full governance stack with input/output validation, Pydantic output contracts, and LangFuse audit logging.

---

## Architecture

### Model Routing

A single `ENV` variable switches the entire model layer. No model names in business logic — everything resolves through `ModelRegistry`.

```
ENV=development  →  Groq (free, fast iteration)
ENV=production   →  Anthropic Claude (quality, demo-ready)
```

Tasks map to exactly two categories:

| Category | Dev model | Prod model | Temperature |
|---|---|---|---|
| `extraction` | `llama-3.1-8b-instant` | `claude-haiku-4-5` | 1.0 |
| `reasoning` | `llama-3.3-70b-versatile` | `claude-sonnet-4-5` | 0.0 |

```python
model = ModelRegistry.get_model("development", "reasoning")
model = ModelRegistry.get_model("production", "extraction", temperature=0.3)
```

`ModelParams` (Pydantic) validates all params before the model is constructed. Call-site `**overrides` win over task defaults.

### Evaluation Pipeline (Course 1 — Complete)

Before building RAG, a prompt evaluation harness was built to test contract generation quality. It demonstrates the same patterns the full pipeline will use.

```
PromptEvaluator
├── generate_dataset()   →  IDEAS_PROMPT | extraction_model  →  test cases (concurrent)
└── run_evaluation()     →  CONTRACT_GENERATION_PROMPT | reasoning_model
                            EVAL_PROMPT | reasoning_model  →  graded results (concurrent)
```

Both phases run with `ThreadPoolExecutor` (`max_concurrent_tasks` controls parallelism). Models are lazy-initialised on first access and reused for the session lifetime.

All LLM output is validated against Pydantic schemas before use:
- `ContractOutput` — validates generated contracts (word count, section count)
- `EvalOutput` — validates grader output (score range, reasoning length)

LangChain chains follow a single pattern throughout: `PROMPT_TEMPLATE | model | JsonOutputParser`.

### Ingest Pipeline (Course 2 — In Progress)

```
PDF → parser.py (pypdf) → chunker.py (RecursiveCharacterTextSplitter)
    → OpenAI text-embedding-3-small → ChromaDB
    → FastAPI /ask endpoint → LLM answer synthesis
```

Chunking strategy: 512 tokens, 50-token overlap, recursive character splitting. Metadata per chunk: `source_file`, `page_number`, `chunk_index`.

### Planned Architecture (Courses 3–10)

```
contract-reviewer/
├── core/pipeline.py          # governance pipeline (Course 10)
├── agents/                   # reader · risk · research · advisor (Courses 6–8)
├── retrieval/                # ingest · embed · hybrid_search · reranker (Courses 2–4)
├── multimodal/vision.py      # OCR + image extraction (Course 5)
├── guardrails/               # NeMo · Guardrails AI · Pydantic contracts (Course 10)
├── mcp/tools.py              # Gmail · Calendar · Drive connections (Course 9)
└── observability/langfuse.py # tracing + audit logging (Course 10)
```

---

## Tech Stack

| Layer | Technology | Stage |
|---|---|---|
| API | FastAPI + uvicorn | Course 2 |
| Embeddings | OpenAI `text-embedding-3-small` | Course 2 |
| Vector DB | ChromaDB → Pinecone | Courses 2–3 |
| Hybrid Search | BM25 + semantic | Course 4 |
| Reranking | Cross-encoder | Course 4 |
| Vision / OCR | GPT-4o vision | Course 5 |
| Agent framework | LangChain | Course 6 |
| Orchestration | LangGraph | Course 7 |
| Multi-agent | CrewAI | Course 8 |
| External tools | MCP servers | Course 9 |
| Rails | NeMo Guardrails + Guardrails AI | Course 10 |
| Observability | LangFuse | Course 10 |

---

## Setup

**Requirements:** Python 3.12+, [`uv`](https://docs.astral.sh/uv/)

```bash
git clone <repo>
cd Lex_graph_project

uv sync

cp .env.example .env
# Fill in GROQ_API_KEY (free at console.groq.com) and OPENAI_API_KEY
```

### Environment Variables

```env
ENV=development              # development = Groq | production = Anthropic

GROQ_API_KEY=                # required for ENV=development
ANTHROPIC_API_KEY=           # required for ENV=production

OPENAI_API_KEY=              # required for embeddings (both envs)
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

CHROMA_PERSIST_DIR=./data/chroma
```

---

## Running

```bash
# Run the prompt evaluation pipeline (Course 1 output)
uv run python main.py

# Start the FastAPI server (Course 2 — once ingest is complete)
uv run uvicorn main:app --reload

# Tests
uv run pytest
uv run pytest tests/test_file.py::test_name -v
```

---

## Course Progress

| # | Topic | Status |
|---|---|---|
| 1 | Foundations + Prompt Evaluation | ✅ Complete |
| 2 | Build RAG Applications: Get Started | 🔄 In Progress |
| 3 | Vector Databases for RAG | ⬜ |
| 4 | Advanced RAG with Retrievers | ⬜ |
| 5 | Multimodal Generative AI | ⬜ |
| 6 | Fundamentals of Building AI Agents | ⬜ |
| 7 | Agentic AI with LangChain and LangGraph | ⬜ |
| 8 | Multi-agent: CrewAI, AutoGen, BeeAI | ⬜ |
| 9 | Build AI Agents using MCP | ⬜ |
| 10 | RAG and Agentic AI Capstone | ⬜ |

---

*Built by Salman — AI Engineer*
