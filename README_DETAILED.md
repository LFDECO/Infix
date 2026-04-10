# Social-to-Lead Agentic Workflow — Detailed Implementation README

This document is a deep-dive companion to `README.md`.
It explains each **folder** and **file** in the project using:
- **What**: what this part does
- **Why**: why it exists and which concept it supports
- **How**: how it is implemented and how to work with it
- **Next**: what to do next to evolve it for production

---

## 1) Project Root Overview

### Folder: `project_root/`

**What**  
Top-level container that wires together agent orchestration, retrieval, tools, memory, utilities, tests, and configuration.

**Why**  
A clear root structure prevents monolithic growth and supports modular scaling.

**How**  
Root keeps entrypoint, dependency manifest, and documentation; functional concerns are split into dedicated subfolders.

**Next**  
Add CI (`.github/workflows`), lint configs (`ruff`, `mypy`), and deployment manifests (`Dockerfile`, `.env.example`).

---

## 2) Root Files

### File: `app.py`

**What**  
CLI entrypoint that starts an interactive loop and sends user turns to the agent.

**Why**  
Gives a fast local harness to test multi-turn behavior without external integrations.

**How**  
Loads config via `ConfigLoader`, initializes `SocialLeadAgent`, loops on user input, exits on `exit`/`quit`.

**Next**  
Add command flags (e.g., `--provider`, `--debug`) and transcript export.

---

### File: `requirements.txt`

**What**  
Python dependency manifest.

**Why**  
Ensures reproducible installation of LangGraph, LangChain provider adapters, dotenv, and pytest.

**How**  
`pip install -r requirements.txt` installs runtime + test packages.

**Next**  
Pin exact versions for production lock-step reproducibility and add a lockfile strategy.

---

### File: `README.md`

**What**  
Primary quick-start documentation.

**Why**  
Gives setup/run guidance, architecture summary, and WhatsApp integration direction.

**How**  
Structured into setup, run, tests, architecture, and extension notes.

**Next**  
Keep this file concise; maintain deeper design details in `README_DETAILED.md`.

---

## 3) Configuration Layer

### Folder: `config/`

**What**  
Centralized configuration + LLM provider abstraction.

**Why**  
Separates environment/runtime concerns from business logic.

**How**  
Uses JSON defaults + env overrides; provider factory returns active LLM client.

**Next**  
Add strict schema validation and environment profile support (`dev/stage/prod`).

---

### File: `config/__init__.py`

**What**  
Package marker for configuration module.

**Why**  
Allows clean imports like `from config.settings import AppConfig`.

**How**  
Minimal module file.

**Next**  
No immediate change needed.

---

### File: `config/app_config.json`

**What**  
Default app-level runtime values (`provider`, `model_name`, KB path, memory size).

**Why**  
Provides predictable local defaults without requiring env vars for every run.

**How**  
Loaded by `ConfigLoader` and overridden by environment variables when present.

**Next**  
Create separate JSON profiles or move to typed YAML config for larger environments.

---

### File: `config/settings.py`

**What**  
Defines `AppConfig` dataclass and `ConfigLoader`.

**Why**  
Strongly typed config reduces runtime mistakes and centralizes config loading.

**How**  
Loads `.env`, reads JSON config, applies env overrides, resolves absolute KB path.

**Next**  
Add validation rules (allowed providers, positive `max_memory_turns`, valid file paths).

---

### File: `config/providers.py`

**What**  
LLM abstraction with:
- `LLMClient` interface
- `MockLLMClient` for offline testing
- LangChain wrappers for OpenAI/Gemini/Claude

**Why**  
Keeps model vendor logic isolated so core agent flow stays provider-agnostic.

**How**  
Factory `build_llm_client(config)` chooses provider; provider-specific builders validate required API keys.

**Next**  
Add retries, timeout controls, token accounting, and structured error mapping.

---

## 4) Agent Logic Layer

### Folder: `agent/`

**What**  
Intent classification and main orchestration workflow.

**Why**  
This is the decision layer that routes conversations by intent.

**How**  
Combines classifier + LangGraph state machine + handlers for greeting/inquiry/high-intent flow.

**Next**  
Add confidence thresholds and fallback policy when classifier is uncertain.

---

### File: `agent/__init__.py`

**What**  
Package marker.

**Why**  
Enables modular imports.

**How**  
Minimal module.

**Next**  
No immediate changes.

---

### File: `agent/intent_classifier.py`

**What**  
Intent classifier module with structured output (`IntentResult`).

**Why**  
Explicit intent routing is required for controlled behavior and lead flow gating.

**How**  
Prompts LLM for strict JSON (`intent`, `confidence`, `reasoning`), parses safely, and uses keyword fallback if parsing fails.

**Next**  
Add evaluation set + confusion matrix tracking to improve classification quality.

---

### File: `agent/workflow.py`

**What**  
Main `SocialLeadAgent` class and LangGraph flow.

**Why**  
Implements the full interaction contract:
- classify intent
- answer inquiries with RAG
- collect lead fields
- trigger tool only when ready

**How**  
Defines typed graph state and nodes:
- `classify_intent`
- `handle_greeting`
- `handle_inquiry`
- `handle_high_intent`
Then conditionally routes based on intent.

**Next**  
Persist memory outside process (Redis/DB) and add observability hooks per node execution.

---

## 5) Retrieval (RAG) Layer

### Folder: `rag/`

**What**  
Knowledge loading, retrieval, and answer generation pipeline.

**Why**  
Grounds responses in local domain data to reduce hallucinations.

**How**  
Loads JSON docs → keyword ranking retriever → context-augmented LLM response.

**Next**  
Upgrade to embedding-based retrieval and add metadata filters/reranking.

---

### File: `rag/__init__.py`

**What**  
Package marker.

**Why**  
Supports clean module imports.

**How**  
Minimal module.

**Next**  
No immediate change.

---

### File: `rag/knowledge_base.py`

**What**  
Loads local JSON into typed `KnowledgeDocument` objects.

**Why**  
Typed document model is safer and easier to reason about than ad-hoc dicts.

**How**  
Reads `knowledge_base.json`, validates existence, maps each item to dataclass fields.

**Next**  
Add schema checks for malformed documents and optional Markdown loader support.

---

### File: `rag/retriever.py`

**What**  
Deterministic keyword-overlap retriever.

**Why**  
Simple local retrieval keeps skeleton lightweight and runnable without vector DB dependencies.

**How**  
Tokenizes query, scores documents by token presence in title/content/tags, returns top-k matches.

**Next**  
Add BM25 or vector index for better semantic relevance.

---

### File: `rag/pipeline.py`

**What**  
End-to-end RAG response method (`answer_query`).

**Why**  
Encapsulates retrieval + context formatting + grounded generation in one reusable service.

**How**  
Retrieves docs, formats context, prompts LLM to answer only from context, returns answer + source docs.

**Next**  
Return citations/snippets and confidence signals to improve traceability.

---

## 6) Tooling Layer

### Folder: `tools/`

**What**  
Side-effecting actions that agent can execute (currently lead capture).

**Why**  
Separating tools from orchestration keeps business operations testable and replaceable.

**How**  
`LeadCaptureTool` validates fields and stores mock records.

**Next**  
Replace in-memory storage with CRM API/database adapter.

---

### File: `tools/__init__.py`

**What**  
Package marker.

**Why**  
Enables standard package imports.

**How**  
Minimal module.

**Next**  
No immediate change.

---

### File: `tools/lead_capture.py`

**What**  
`mock_lead_capture` equivalent implementation via `LeadCaptureTool.execute(name, email, platform)`.

**Why**  
Implements required lead capture action while enforcing required fields and email validity.

**How**  
Validates inputs, generates UUID lead ID, stores `LeadRecord`, returns structured output.

**Next**  
Add idempotency and duplicate detection (`email + platform` constraints).

---

## 7) Memory & State Layer

### Folder: `memory/`

**What**  
Conversation and lead-progress state management.

**Why**  
Multi-turn continuity is mandatory for collection flows and context-aware behavior.

**How**  
Maintains bounded turn buffer, current intent, lead fields, and capture status.

**Next**  
Introduce persistence and expiry policies for long-lived user sessions.

---

### File: `memory/__init__.py`

**What**  
Package marker.

**Why**  
Supports clean imports.

**How**  
Minimal module.

**Next**  
No immediate change.

---

### File: `memory/conversation_memory.py`

**What**  
`AgentMemory` plus `Turn` model for conversation and lead-state handling.

**Why**  
Encapsulates all mutable state in one place, reducing logic spread across nodes.

**How**  
Uses `deque(maxlen=6 default)` for bounded memory; tracks lead fields and helper methods:
- `missing_fields()`
- `is_lead_ready()`
- `is_lead_collection_in_progress()`

**Next**  
Add serialization methods for storing/restoring session state.

---

## 8) Utility Layer

### Folder: `utils/`

**What**  
Shared helper functions for parsing and validation.

**Why**  
Avoids repeated logic and keeps modules focused.

**How**  
Contains JSON parsing fallback and input extraction/validation helpers.

**Next**  
Split into submodules (`parsing/`, `validation/`) as utility scope grows.

---

### File: `utils/__init__.py`

**What**  
Package marker.

**Why**  
Enables modular imports.

**How**  
Minimal module.

**Next**  
No immediate change.

---

### File: `utils/json_utils.py`

**What**  
Safe JSON extraction helper (`safe_load_json`).

**Why**  
LLM output can be messy; robust parsing prevents crashes in classifier pipeline.

**How**  
Attempts direct JSON parse, then regex object extraction fallback.

**Next**  
Add strict schema validation for required keys.

---

### File: `utils/validators.py`

**What**  
Field validation and heuristic extraction (`email`, `name`, `platform`).

**Why**  
Lead flow needs light NLU for free-text data collection.

**How**  
Regex-based extraction and normalization; email format validation via compiled regex.

**Next**  
Replace regex extraction with structured LLM extraction + confidence scoring.

---

## 9) Data Layer

### Folder: `data/`

**What**  
Local static knowledge sources for retrieval.

**Why**  
Provides controlled grounding data for RAG responses.

**How**  
Stores JSON list of docs (`id`, `title`, `content`, `tags`).

**Next**  
Add data versioning and incremental document update pipeline.

---

### File: `data/knowledge_base.json`

**What**  
Seed knowledge base content (overview, pricing, onboarding, security).

**Why**  
RAG requires source data; this file is your first local corpus.

**How**  
Loaded by `KnowledgeBase` and used by retriever scoring.

**Next**  
Expand with FAQs, objection handling, and industry-specific use cases.

---

## 10) Test Layer

### Folder: `tests/`

**What**  
Unit + integration-style behavior tests.

**Why**  
Protects routing logic and lead-capture guarantees as code evolves.

**How**  
Pytest modules cover classifier behavior, RAG retrieval, and lead-tool gating.

**Next**  
Add edge-case tests (invalid emails, mixed intents, no-hit retrieval paths).

---

### File: `tests/test_intent_classifier.py`

**What**  
Checks greeting and high-intent intent mapping.

**Why**  
Ensures intent router remains predictable.

**How**  
Uses `MockLLMClient` for deterministic test behavior.

**Next**  
Add borderline utterances and low-confidence fallback scenarios.

---

### File: `tests/test_rag_pipeline.py`

**What**  
Validates RAG returns matching context for pricing queries.

**Why**  
Prevents silent retrieval regressions.

**How**  
Builds pipeline with local KB and asserts non-empty answer + relevant docs.

**Next**  
Add tests for empty/no-match query and source citation formatting.

---

### File: `tests/test_agent_flow.py`

**What**  
Integration-style test for lead capture gating.

**Why**  
Core business rule: tool must run only after `name + email + platform`.

**How**  
Simulates multi-turn user conversation and checks tool invocation count.

**Next**  
Add tests for out-of-order fields and repeated submissions.

---

## 11) Dev/Runtime Generated Folders (Not Core Business Logic)

### Folder: `.venv/`

**What**  
Local virtual environment (project-specific interpreter and packages).

**Why**  
Isolates dependencies from global Python.

**How**  
Created by Python tooling; should usually be excluded from Git.

**Next**  
Ensure `.venv/` is in `.gitignore`.

---

### Folder: `.pytest_cache/`

**What**  
Pytest cache metadata.

**Why**  
Improves test rerun speed.

**How**  
Auto-created by pytest.

**Next**  
Exclude from Git if not already.

---

### Folder: `__pycache__/` (and nested `__pycache__/`)

**What**  
Python bytecode cache.

**Why**  
Speeds interpreter startup/imports.

**How**  
Generated automatically during execution/compilation.

**Next**  
Exclude from Git.

---

## 12) End-to-End Concept Map (Quick Mental Model)

1. User message enters via `app.py`.
2. `SocialLeadAgent` in `agent/workflow.py` receives turn.
3. Intent is classified in `agent/intent_classifier.py`.
4. If inquiry: `rag/pipeline.py` retrieves local context and answers.
5. If high intent: memory tracks field collection in `memory/conversation_memory.py`.
6. Once all required fields are present, `tools/lead_capture.py` executes.
7. Response is returned and conversation turn is persisted in bounded memory.

---

## 13) Recommended Next Milestones

1. **Production Session Persistence**  
   Move in-memory state to Redis/Postgres for webhook scale.
2. **Real CRM Tool Adapter**  
   Replace mock tool with HubSpot/Salesforce integration.
3. **Retriever Upgrade**  
   Add embeddings + vector store + reranker.
4. **Observability**  
   Add structured logs, request IDs, node-level traces, and metrics.
5. **Hardening**  
   Add retries, timeout budgets, fallback responses, and guardrails.
6. **Transport Layer**  
   Add FastAPI webhook service for WhatsApp inbound/outbound.

---

## 14) How to Keep This Document Useful

- Update this file whenever new files/folders are added.
- Keep **What/Why/How/Next** concise and implementation-specific.
- Treat this as onboarding + architectural intent documentation.
- Link design decisions to test files whenever possible.
