# Secure AI Coding Agent — Complete Learning & Building Roadmap

> **Aditya's 8-Week Build-First Curriculum**  
> 70–80 hrs/week · Learn by building · Resume-worthy outcome  
> Every unit = code written, not just concepts read

---

# PHASE 1: PROJECT DECOMPOSITION

Below are all atomic implementation units. Each is small enough to finish in a few hours. Ordered roughly by chronological sequence.

---

## TIER 0 — FOUNDATION (Week 1)

### Unit 1 — Project Scaffold & Docker Compose
**ID:** U01  
**Description:** Set up the repo skeleton, `pyproject.toml`, `Makefile`, `docker-compose.yml` with Postgres + Redis + pgvector, `.env.example`, `.gitignore`. No application logic yet — just a running local environment.  
**Difficulty:** 2/10  
**Estimated Time:** 4 hours  
**Dependencies:** None  
**Resume Relevance:** Medium — signals production habits (pinned deps, Makefile, no secrets in git)

---

### Unit 2 — FastAPI App Skeleton + Health Check
**ID:** U02  
**Description:** Create `src/main.py` with FastAPI lifespan, connect to Postgres and Redis on startup, expose `GET /health` returning `{"status":"ok","db":"ok","redis":"ok"}`.  
**Difficulty:** 2/10  
**Estimated Time:** 3 hours  
**Dependencies:** U01  
**Resume Relevance:** Low (foundational)

---

### Unit 3 — Pydantic Settings / Config Module
**ID:** U03  
**Description:** Create `src/config.py` using `pydantic-settings`. All env vars typed and validated on startup: DB URL, Redis URL, OpenAI key, secret key. No magic strings anywhere else in the codebase.  
**Difficulty:** 2/10  
**Estimated Time:** 2 hours  
**Dependencies:** U01  
**Resume Relevance:** Low (foundational)

---

### Unit 4 — Alembic Setup + Migration 001: Users Table
**ID:** U04  
**Description:** Init Alembic, write and run the first migration: `users` table with UUID primary key, `api_key_hash`, `rate_limit`. Apply with `alembic upgrade head`.  
**Difficulty:** 3/10  
**Estimated Time:** 3 hours  
**Dependencies:** U01, U03  
**Resume Relevance:** Medium

---

### Unit 5 — Alembic Migrations 002–006: Remaining Tables
**ID:** U05  
**Description:** Write migrations for `tasks`, `executions`, `agent_runs`, `memories`, `logs`. All foreign keys, indexes, check constraints, and JSONB columns exactly as specified in Part 5 of the spec.  
**Difficulty:** 4/10  
**Estimated Time:** 4 hours  
**Dependencies:** U04  
**Resume Relevance:** Medium

---

## TIER 1 — DATA LAYER (Week 1–2)

### Unit 6 — asyncpg Connection Pool + Base Repository
**ID:** U06  
**Description:** Create `src/db.py` that initialises an `asyncpg` pool on startup. Write a `BaseRepository` with `execute`, `fetch_one`, `fetch_all` helpers using parameterized queries.  
**Difficulty:** 4/10  
**Estimated Time:** 4 hours  
**Dependencies:** U03, U05  
**Resume Relevance:** Medium

---

### Unit 7 — UserRepository
**ID:** U07  
**Description:** Implement `UserRepository`: `create_user`, `get_by_api_key_hash`, `update_rate_limit`. All methods use the asyncpg pool, return Pydantic models, raise typed exceptions on failure.  
**Difficulty:** 3/10  
**Estimated Time:** 3 hours  
**Dependencies:** U06  
**Resume Relevance:** Low

---

### Unit 8 — TaskRepository
**ID:** U08  
**Description:** Implement `TaskRepository`: `create`, `get_by_id`, `update_status`, `update_fields`, `list_by_user`. Status transitions use the CHECK constraint — handle `asyncpg.PostgresError` for invalid transitions.  
**Difficulty:** 4/10  
**Estimated Time:** 4 hours  
**Dependencies:** U06  
**Resume Relevance:** Medium

---

### Unit 9 — ExecutionRepository + AgentRunRepository
**ID:** U09  
**Description:** Implement `ExecutionRepository.create` and `AgentRunRepository.create` / `list_by_task_id`. These are insert-heavy with JSONB fields.  
**Difficulty:** 3/10  
**Estimated Time:** 3 hours  
**Dependencies:** U06  
**Resume Relevance:** Low

---

### Unit 10 — MemoryRepository (pgvector)
**ID:** U10  
**Description:** Implement `MemoryRepository`: `store(embedding: list[float], ...)` and `find_similar(embedding, limit=5)` using the `<=>` cosine distance operator. Create `ivfflat` index. Profile with `EXPLAIN ANALYZE`.  
**Difficulty:** 6/10  
**Estimated Time:** 5 hours  
**Dependencies:** U06  
**Resume Relevance:** **High** — pgvector is a standout resume skill

---

### Unit 11 — Repository Unit Tests
**ID:** U11  
**Description:** Write 20+ pytest-asyncio tests for all repositories using an in-memory asyncpg pool fixture (real test Postgres in Docker). Cover: happy path, not-found, duplicate key, invalid status transition.  
**Difficulty:** 4/10  
**Estimated Time:** 5 hours  
**Dependencies:** U07–U10  
**Resume Relevance:** Medium (demonstrates test discipline)

---

## TIER 2 — SECURE EXECUTION ENGINE (Week 2)

### Unit 12 — Sandbox Dockerfile
**ID:** U12  
**Description:** Write `src/execution/sandbox.Dockerfile` based on `python:3.11-slim`. Remove pip, curl, shell if possible. Build as `agent-sandbox:latest`. Verify image has minimal attack surface.  
**Difficulty:** 4/10  
**Estimated Time:** 3 hours  
**Dependencies:** U01  
**Resume Relevance:** **High** — custom hardened image is rare in student projects

---

### Unit 13 — DockerExecutor Core
**ID:** U13  
**Description:** Implement `DockerExecutor._run_code_sync()`: create container with 128MB RAM, 0.5 CPU, no network, read-only root, tmpfs at `/tmp`, user 65534. Capture stdout/stderr/exit_code. Return `ExecutionResult`. Use `try/finally` to always remove the container.  
**Difficulty:** 7/10  
**Estimated Time:** 8 hours  
**Dependencies:** U12  
**Resume Relevance:** **High** — the hardest unit in the project, major differentiator

---

### Unit 14 — DockerExecutor Async Wrapper + Timeout
**ID:** U14  
**Description:** Wrap `_run_code_sync` with `loop.run_in_executor()` to make it async. Implement timeout: if container runs longer than `timeout_s`, call `container.stop()` and set `timed_out=True` in the result.  
**Difficulty:** 6/10  
**Estimated Time:** 4 hours  
**Dependencies:** U13  
**Resume Relevance:** **High**

---

### Unit 15 — seccomp Profile
**ID:** U15  
**Description:** Write `src/execution/seccomp_profile.json` based on Docker's default profile. Add additional blocked syscalls relevant to Python code execution. Apply via `security_opt` in the executor. Verify with `docker inspect`.  
**Difficulty:** 7/10  
**Estimated Time:** 4 hours  
**Dependencies:** U13  
**Resume Relevance:** **Very High** — almost no students implement this

---

### Unit 16 — DockerExecutor Tests (15 Tests)
**ID:** U16  
**Description:** Write 15 pytest tests: successful execution, syntax error, runtime error, infinite loop (timeout), memory bomb, network access attempt, file write outside /tmp, fork bomb (pids-limit), large stdout truncation, multi-line code, import of allowed stdlib, import of requests (no network = fail gracefully), container cleanup verification, duration_ms accuracy, exit code 137 (OOM).  
**Difficulty:** 5/10  
**Estimated Time:** 6 hours  
**Dependencies:** U14, U15  
**Resume Relevance:** High

---

## TIER 3 — LLM SERVICE LAYER (Week 2–3)

### Unit 17 — Pydantic Output Models for LLM
**ID:** U17  
**Description:** Define `Plan`, `Code`, `Evaluation`, `ExecutionError` as Pydantic v2 models in `src/models/`. These are what the LLM must return and what the agent passes between phases.  
**Difficulty:** 3/10  
**Estimated Time:** 2 hours  
**Dependencies:** U03  
**Resume Relevance:** Medium

---

### Unit 18 — Prompt Templates
**ID:** U18  
**Description:** Create `src/agent/prompts/planner.py`, `coder.py`, `evaluator.py` with the system/user prompt strings as constants. Implement `format_memory_context()` and `format_error_context()` helpers. No logic here — just strings.  
**Difficulty:** 2/10  
**Estimated Time:** 2 hours  
**Dependencies:** U17  
**Resume Relevance:** Low (but important for maintainability)

---

### Unit 19 — LLMService Core (generate_plan + generate_code)
**ID:** U19  
**Description:** Implement `LLMService` with `generate_plan(task, memories) → Plan` and `generate_code(task, plan, error_history, memories) → Code`. Parse JSON from LLM response. Raise `LLMParseError` on malformed output. Track token usage.  
**Difficulty:** 5/10  
**Estimated Time:** 5 hours  
**Dependencies:** U17, U18  
**Resume Relevance:** High

---

### Unit 20 — LLMService Evaluator + Retry Logic
**ID:** U20  
**Description:** Implement `generate_evaluation(task, code, execution) → Evaluation`. Add exponential backoff retry (max 3 attempts) on `RateLimitError` using `tenacity`. Log all LLM calls with token counts.  
**Difficulty:** 5/10  
**Estimated Time:** 4 hours  
**Dependencies:** U19  
**Resume Relevance:** High

---

### Unit 21 — LLMServiceMock + LLM Tests
**ID:** U21  
**Description:** Create `LLMServiceMock` that returns hardcoded `Plan`, `Code`, `Evaluation` objects. Write 8 tests: valid plan generation, valid code generation, malformed JSON handling, rate limit retry, token tracking, evaluator success/failure paths.  
**Difficulty:** 4/10  
**Estimated Time:** 4 hours  
**Dependencies:** U20  
**Resume Relevance:** Medium

---

## TIER 4 — AGENT LOOP (Week 3)

### Unit 22 — TaskStatus State Machine
**ID:** U22  
**Description:** Create `src/agent/state_machine.py`: `TaskStatus` enum + `VALID_TRANSITIONS` dict. Implement `can_transition(from, to) → bool`. This enforces agent loop correctness at the code level.  
**Difficulty:** 3/10  
**Estimated Time:** 2 hours  
**Dependencies:** U17  
**Resume Relevance:** Medium (state machines are an interview topic)

---

### Unit 23 — EventBus (Redis Pub/Sub)
**ID:** U23  
**Description:** Implement `src/services/event_bus.py`: `publish(channel, event_dict)` and `subscribe(channel) → AsyncGenerator`. Use `aioredis`. This is the bridge between the agent worker and WebSocket clients.  
**Difficulty:** 5/10  
**Estimated Time:** 4 hours  
**Dependencies:** U03  
**Resume Relevance:** High

---

### Unit 24 — MemoryService
**ID:** U24  
**Description:** Implement `MemoryService.store(task_id, task_description, code, execution_summary)` — generates embedding via OpenAI API, persists to `memories` table. Implement `retrieve(task_description, k=3) → list[Memory]` — embeds query, runs pgvector similarity search.  
**Difficulty:** 6/10  
**Estimated Time:** 5 hours  
**Dependencies:** U10, U19  
**Resume Relevance:** **Very High** — RAG + vector memory is a top resume signal

---

### Unit 25 — AgentOrchestrator (Core Loop)
**ID:** U25  
**Description:** Implement `AgentOrchestrator.run(task_id)` — the full state machine: PLANNING → CODING → EXECUTING → EVALUATING → (DEBUGGING → CODING) loop with `error_history`, max retries, and COMPLETED/FAILED terminal states. Every transition publishes to Redis and persists to `agent_runs`.  
**Difficulty:** 8/10  
**Estimated Time:** 10 hours  
**Dependencies:** U08, U09, U14, U20, U22, U23, U24  
**Resume Relevance:** **Very High** — this is the headline feature

---

### Unit 26 — Celery Worker Integration
**ID:** U26  
**Description:** Create `src/worker/celery_app.py` and `tasks.py`. Implement `@celery.task run_agent_task(task_id)` that instantiates `AgentOrchestrator` and calls `.run()`. Configure Celery broker (Redis) and result backend.  
**Difficulty:** 5/10  
**Estimated Time:** 4 hours  
**Dependencies:** U25  
**Resume Relevance:** High — Celery is production standard

---

### Unit 27 — Agent Loop Tests (10 State Machine Tests)
**ID:** U27  
**Description:** Write 10 tests using `LLMServiceMock` and a mock `DockerExecutor`: successful first attempt, successful on retry 2, fail after max retries, LLM failure during planning (clean FAILED), LLM failure during coding, executor timeout handling, memory retrieved on start, memory stored on success, error_history grows across retries, events published to Redis.  
**Difficulty:** 6/10  
**Estimated Time:** 6 hours  
**Dependencies:** U25, U21  
**Resume Relevance:** High

---

## TIER 5 — API LAYER (Week 4)

### Unit 28 — API Key Auth Middleware
**ID:** U28  
**Description:** Implement `src/middleware/auth.py`: extract `X-API-Key` header, hash with bcrypt, look up in `users` table. Return `HTTP 401` on failure. Inject `current_user` as a FastAPI dependency.  
**Difficulty:** 4/10  
**Estimated Time:** 3 hours  
**Dependencies:** U07  
**Resume Relevance:** Medium

---

### Unit 29 — Rate Limiting Middleware (Redis Sliding Window)
**ID:** U29  
**Description:** Implement a Redis sliding window counter: `ZADD + ZREMRANGEBYSCORE + ZCOUNT` per user per hour. Return `HTTP 429` after 10 requests/hour. The key is `ratelimit:{user_id}`.  
**Difficulty:** 6/10  
**Estimated Time:** 4 hours  
**Dependencies:** U28  
**Resume Relevance:** High — production rate limiting is an interview classic

---

### Unit 30 — Task Submission Endpoint (POST /api/tasks)
**ID:** U30  
**Description:** Implement `POST /api/tasks`: validate Pydantic request model, insert task into DB with status PENDING, enqueue `run_agent_task.delay(task_id)` to Celery, return `{task_id, status: "PENDING"}`. Must not block — the Celery call is fire-and-forget.  
**Difficulty:** 4/10  
**Estimated Time:** 3 hours  
**Dependencies:** U08, U26, U28, U29  
**Resume Relevance:** Medium

---

### Unit 31 — Task Query Endpoints (GET /api/tasks/{id} + logs)
**ID:** U31  
**Description:** Implement `GET /api/tasks/{task_id}` (full task state + executions) and `GET /api/tasks/{task_id}/logs` (all agent run events). Both require auth. Use `AgentRunRepository.list_by_task_id`.  
**Difficulty:** 3/10  
**Estimated Time:** 3 hours  
**Dependencies:** U09, U28  
**Resume Relevance:** Low

---

### Unit 32 — WebSocket Hub + ConnectionManager
**ID:** U32  
**Description:** Implement `ConnectionManager` class: `connect(websocket, task_id)`, `disconnect(websocket, task_id)`, `broadcast_to_task(task_id, message)`. Stores active connections in a dict. Thread-safe with asyncio.  
**Difficulty:** 5/10  
**Estimated Time:** 4 hours  
**Dependencies:** U02  
**Resume Relevance:** High

---

### Unit 33 — WebSocket Endpoint + Redis Subscriber
**ID:** U33  
**Description:** Implement `WebSocket /ws/tasks/{task_id}`. On connect, subscribe to Redis channel `agent:{task_id}:events`. Forward each Redis message as JSON to the WebSocket client. Handle `WebSocketDisconnect` gracefully.  
**Difficulty:** 7/10  
**Estimated Time:** 6 hours  
**Dependencies:** U23, U32  
**Resume Relevance:** **Very High** — async WebSocket + Redis pub/sub fanout is a systems engineering demonstration

---

### Unit 34 — Metrics Endpoint
**ID:** U34  
**Description:** Implement `GET /api/metrics`: query `tasks` table for success rate, avg execution time, retry rate; `memories` table for count. Return JSON. No external monitoring tool needed at this stage.  
**Difficulty:** 3/10  
**Estimated Time:** 3 hours  
**Dependencies:** U08, U09  
**Resume Relevance:** Medium

---

### Unit 35 — API Integration Tests
**ID:** U35  
**Description:** Write end-to-end API tests using `httpx.AsyncClient` + `pytest-asyncio`. Test: task creation returns 201, unauthorized request returns 401, rate limit returns 429, WebSocket receives events from mock agent, `GET /health` returns 200.  
**Difficulty:** 5/10  
**Estimated Time:** 5 hours  
**Dependencies:** U30–U34  
**Resume Relevance:** Medium

---

## TIER 6 — FRONTEND (Week 5)

### Unit 36 — React + Vite + Tailwind Setup
**ID:** U36  
**Description:** Scaffold a React (TypeScript) project with Vite. Install Tailwind. Create basic layout: header, sidebar, main content area. Add Axios for API calls. Point to backend at `http://localhost:8000`.  
**Difficulty:** 2/10  
**Estimated Time:** 3 hours  
**Dependencies:** U30  
**Resume Relevance:** Low (scaffolding)

---

### Unit 37 — Task Submission Form Component
**ID:** U37  
**Description:** Build `TaskSubmitForm.tsx`: textarea for task description, submit button, loading state, error display. On submit: POST to `/api/tasks` with API key header, redirect to task detail page on success.  
**Difficulty:** 3/10  
**Estimated Time:** 3 hours  
**Dependencies:** U36  
**Resume Relevance:** Low

---

### Unit 38 — Task List Component
**ID:** U38  
**Description:** Build `TaskList.tsx`: poll `GET /api/tasks` every 5 seconds, display each task with status badge (color-coded: PENDING=gray, RUNNING=yellow, COMPLETED=green, FAILED=red), timestamp, truncated description. Clicking a row navigates to detail page.  
**Difficulty:** 3/10  
**Estimated Time:** 3 hours  
**Dependencies:** U36  
**Resume Relevance:** Low

---

### Unit 39 — WebSocket Hook (useAgentStream)
**ID:** U39  
**Description:** Build `useAgentStream.ts` custom hook. Opens WebSocket to `/ws/tasks/{task_id}`. Appends incoming JSON events to a local array. Auto-reconnects with exponential backoff on disconnect. Exposes `events`, `isConnected`, `error`.  
**Difficulty:** 6/10  
**Estimated Time:** 5 hours  
**Dependencies:** U33, U36  
**Resume Relevance:** **High** — custom WebSocket hook with reconnect logic is impressive

---

### Unit 40 — Agent Event Log + Code Viewer Component
**ID:** U40  
**Description:** Build `AgentEventLog.tsx`: renders a scrolling live log of events from `useAgentStream`. Each event row shows event type (colored), timestamp, and expandable JSON data. Build `CodeViewer.tsx`: syntax-highlighted code block using Prism.js for the final generated code.  
**Difficulty:** 4/10  
**Estimated Time:** 4 hours  
**Dependencies:** U39  
**Resume Relevance:** High (visual demo impact)

---

### Unit 41 — Task Detail Page
**ID:** U41  
**Description:** Compose `TaskDetail.tsx`: left panel = live event log (U40), right panel = code viewer + execution result (stdout/stderr/exit_code/duration). Load initial task state via REST, then subscribe WebSocket for live updates. Handle COMPLETED and FAILED terminal states.  
**Difficulty:** 5/10  
**Estimated Time:** 4 hours  
**Dependencies:** U38–U40  
**Resume Relevance:** **High** — this is what recruiters see in screenshots

---

## TIER 7 — MEMORY SUBSYSTEM (Week 6)

### Unit 42 — Embedding Generation (OpenAI)
**ID:** U42  
**Description:** Implement `src/services/embedding.py`: async wrapper around OpenAI's `text-embedding-3-small` API. Input: string. Output: `list[float]` (1536 dimensions). Add retry logic for rate limits. Log token usage.  
**Difficulty:** 3/10  
**Estimated Time:** 2 hours  
**Dependencies:** U03  
**Resume Relevance:** Medium

---

### Unit 43 — MemoryService Full Integration
**ID:** U43  
**Description:** Wire up `MemoryService.store()` and `retrieve()` end-to-end: embedding → pgvector → retrieval. Add deduplication: before storing, check if a task with cosine similarity > 0.98 already exists. Integrate `retrieve()` call into `AgentOrchestrator.run()` before the planning step.  
**Difficulty:** 6/10  
**Estimated Time:** 5 hours  
**Dependencies:** U24, U42, U25  
**Resume Relevance:** **Very High**

---

### Unit 44 — Memory Debug Endpoint + Tests
**ID:** U44  
**Description:** Implement `GET /api/memories` (auth required): return last 20 memories with description, code snippet, similarity score if queried with `?query=`. Write 6 tests: store → retrieve retrieves it, duplicate suppression, top-k ordering by similarity, empty state.  
**Difficulty:** 4/10  
**Estimated Time:** 4 hours  
**Dependencies:** U43  
**Resume Relevance:** Medium

---

## TIER 8 — SECURITY HARDENING & OBSERVABILITY (Week 7)

### Unit 45 — Structured Logging (structlog)
**ID:** U45  
**Description:** Replace all `print`/`logging` calls with `structlog`. Configure JSON output format. Add `trace_id` (UUID per request) to every log entry using context variables. Log every agent state transition with `task_id`, `event_type`, `duration_ms`.  
**Difficulty:** 4/10  
**Estimated Time:** 4 hours  
**Dependencies:** U25, U30  
**Resume Relevance:** Medium (but signals production maturity)

---

### Unit 46 — Audit Log Table + Request Logging Middleware
**ID:** U46  
**Description:** Implement `src/middleware/logging.py`: log every HTTP request to the `logs` table with `user_id`, `endpoint`, `method`, `ip_address`, `status_code`, `duration_ms`. Write `LogRepository.create`. The log table should be append-only.  
**Difficulty:** 4/10  
**Estimated Time:** 3 hours  
**Dependencies:** U28, U06  
**Resume Relevance:** Medium

---

### Unit 47 — Threat Model Document (SECURITY.md)
**ID:** U47  
**Description:** Write `docs/SECURITY.md`: 10-item threat model table (threat, attack vector, mitigation, residual risk). Cover: container escape, network exfiltration, fork bomb, memory bomb, CPU exhaustion, privilege escalation, prompt injection, API key theft, rate limit bypass, disk exhaustion. This is your interview talking point.  
**Difficulty:** 3/10  
**Estimated Time:** 3 hours  
**Dependencies:** U15, U16  
**Resume Relevance:** **Very High** — the document itself is a resume artifact

---

### Unit 48 — End-to-End Integration Test
**ID:** U48  
**Description:** Write `tests/integration/test_agent_e2e.py`: submit "write a function that computes the nth Fibonacci number and test it with n=10" via API, wait for COMPLETED status (poll), assert `final_output` contains `55`. This is the MVP acceptance test from the spec.  
**Difficulty:** 5/10  
**Estimated Time:** 4 hours  
**Dependencies:** All prior units  
**Resume Relevance:** High

---

## TIER 9 — POLISH & PRODUCTION DOCS (Week 8)

### Unit 49 — GitHub Actions CI Pipeline
**ID:** U49  
**Description:** Write `.github/workflows/ci.yml`: on push, run `ruff` lint, `pytest` with coverage report, build Docker images. Badge in README. Ensures the repo stays green.  
**Difficulty:** 3/10  
**Estimated Time:** 3 hours  
**Dependencies:** U48  
**Resume Relevance:** High (signals production maturity)

---

### Unit 50 — Benchmark Script + Performance Measurements
**ID:** U50  
**Description:** Implement `scripts/benchmark.py` from the spec. Run 5 tasks × 5 times each. Measure p50/p95/p99 completion times and success rate. Fill in real numbers in `BENCHMARKS.md` and `README.md`. Fabricated numbers are spotted immediately.  
**Difficulty:** 3/10  
**Estimated Time:** 3 hours  
**Dependencies:** U48  
**Resume Relevance:** **High** — real measured benchmarks set you apart

---

### Unit 51 — README, Architecture Diagram, Demo GIF
**ID:** U51  
**Description:** Write the final `README.md` per the template in Part 11 of the spec. Create `docs/architecture.png` (export from draw.io or Excalidraw). Record `docs/demo.gif` (LICEcap or OBS) showing the full happy path: submit → stream → result.  
**Difficulty:** 3/10  
**Estimated Time:** 5 hours  
**Dependencies:** U41, U50  
**Resume Relevance:** **Very High** — the GIF is what gets clicks on GitHub

---

### Unit 52 — Seed Script + Load Test
**ID:** U52  
**Description:** Write `scripts/seed_db.py` (create test user + 5 sample tasks) and `scripts/load_test.py` (10 concurrent task submissions using `asyncio.gather`). Verify the system handles concurrency without deadlocks.  
**Difficulty:** 4/10  
**Estimated Time:** 3 hours  
**Dependencies:** U48  
**Resume Relevance:** Medium

---

# PHASE 2: DEPENDENCY GRAPH

## Tree View

```
U01 (Scaffold)
├── U02 (FastAPI skeleton)
├── U03 (Config)
│   └── U04 (Migration: users)
│       └── U05 (Migrations: remaining tables)
│           └── U06 (asyncpg pool + BaseRepo)
│               ├── U07 (UserRepo)
│               │   └── U28 (Auth middleware)
│               │       ├── U29 (Rate limiting)
│               │       └── U30 (POST /api/tasks)
│               │           └── U35 (API integration tests)
│               ├── U08 (TaskRepo)
│               │   └── U31 (GET endpoints)
│               ├── U09 (ExecutionRepo + AgentRunRepo)
│               │   └── U34 (Metrics endpoint)
│               └── U10 (MemoryRepo / pgvector)
│                   └── U11 (Repo unit tests)
│
└── U12 (Sandbox Dockerfile)
    └── U13 (DockerExecutor core)
        └── U14 (Async wrapper + timeout)
            ├── U15 (seccomp profile)
            └── U16 (Executor tests)
                └── U25 (AgentOrchestrator) ←───────────────┐
                                                              │
U17 (Output models)                                          │
└── U18 (Prompt templates)                                   │
    └── U19 (LLMService: plan + code)                       │
        └── U20 (LLMService: evaluator + retry)             │
            └── U21 (LLMServiceMock + tests)                │
                                                             │
U22 (State machine)──────────────────────────────────────────┤
U23 (EventBus: Redis pub/sub)────────────────────────────────┤
U24 (MemoryService)──────────────────────────────────────────┘
    └── U25 (AgentOrchestrator)
        └── U26 (Celery worker)
            └── U27 (Agent loop tests)
                └── U30 (POST /api/tasks)

U32 (ConnectionManager)
└── U33 (WebSocket endpoint)
    └── U35 (API integration tests)

U36 (React scaffold)
├── U37 (Submit form)
├── U38 (Task list)
└── U39 (useAgentStream hook)
    └── U40 (EventLog + CodeViewer)
        └── U41 (Task detail page)

U42 (Embedding service)
└── U43 (MemoryService full integration)
    └── U44 (Memory endpoint + tests)

U45 (structlog)
U46 (Audit log middleware)
U47 (SECURITY.md)
U48 (E2E integration test)
└── U49 (CI pipeline)
└── U50 (Benchmarks)
└── U51 (README + demo GIF)
└── U52 (Seed + load test)
```

## Topological Ordering (Follow This Sequence)

```
U01 → U03 → U02 → U04 → U05 → U06
→ U07 → U08 → U09 → U10 → U11
→ U12 → U13 → U14 → U15 → U16
→ U17 → U18 → U19 → U20 → U21
→ U22 → U23 → U24
→ U25 → U26 → U27
→ U28 → U29 → U30 → U31 → U32 → U33 → U34 → U35
→ U36 → U37 → U38 → U39 → U40 → U41
→ U42 → U43 → U44
→ U45 → U46 → U47 → U48
→ U49 → U50 → U51 → U52
```

**What can be delayed:** U36–U41 (frontend), U47 (SECURITY.md), U49 (CI), U50–U52 (polish)  
**What cannot be skipped:** U01–U16, U25 — these are the core pipeline  
**MVP is complete at:** U30 + U25 + U16 + U33 (backend only, no frontend)

---

# PHASE 3: LEARNING REQUIREMENTS PER UNIT

| Unit | Must Know Deeply | Must Know Moderately | Learn Just Enough |
|------|-----------------|---------------------|-------------------|
| U01 | `pyproject.toml`, Docker Compose | Makefile syntax | `.gitignore` patterns |
| U02 | FastAPI lifespan, async startup | Starlette internals | ASGI protocol |
| U03 | `pydantic-settings`, env vars | Python dotenv | 12-factor app |
| U04–U05 | Alembic migrations, SQL DDL | asyncpg types | PostgreSQL internals |
| U06 | `asyncpg.create_pool()`, parameterized queries | Connection pool sizing | PgBouncer |
| U07–U09 | Repository pattern, async/await | Transaction management | Unit of Work pattern |
| U10 | `pgvector` extension, cosine distance, `ivfflat` index | Embedding dimensions | ANN algorithms |
| U11 | `pytest-asyncio`, fixtures | `pytest.mark` | Coverage tooling |
| U12 | Dockerfile multi-stage builds | Image layers | OCI spec |
| U13 | `docker-py` SDK, container resource limits, cgroups | Docker networking | runc |
| U14 | `asyncio.get_event_loop().run_in_executor()`, ThreadPoolExecutor | Blocking vs non-blocking I/O | GIL implications |
| U15 | seccomp profiles, syscalls, Linux security | Namespaces | AppArmor |
| U16 | pytest fixtures for Docker, parametrize | Mock context managers | Contract testing |
| U17 | Pydantic v2 models, validators | `model_config`, JSON schema | TypeAdapter |
| U18 | f-string templates, string formatting | Jinja2 | Prompt engineering theory |
| U19–U20 | OpenAI API (messages, structured output), `tenacity` | Token counting | LLM internals |
| U21 | `unittest.mock`, `AsyncMock` | `pytest-mock` | Property-based testing |
| U22 | State machine pattern, Python enums | `transitions` library | Statechart formalism |
| U23 | Redis Pub/Sub, `aioredis`, `AsyncGenerator` | Redis data structures | Kafka comparison |
| U24 | Embedding similarity, cosine distance math | OpenAI embedding API | Approximate vs exact search |
| U25 | Agent loop design, error accumulation, async control flow | Reflexion paper | ReAct paper |
| U26 | Celery tasks, Redis broker, worker concurrency | Celery beat | RabbitMQ |
| U27 | Dependency injection in tests, mock chaining | Test doubles taxonomy | Integration vs unit |
| U28 | bcrypt hashing, HTTP middleware, `Depends()` | JWT vs API key tradeoffs | OAuth2 |
| U29 | Redis sorted sets (ZADD/ZRANGEBYSCORE), sliding window algorithm | Token bucket vs sliding window | Leaky bucket |
| U30 | FastAPI request/response models, fire-and-forget tasks | Background tasks | CQRS pattern |
| U31 | FastAPI path params, response serialization | Pagination | HATEOAS |
| U32 | Python dict thread-safety, `asyncio.Lock` | Connection lifecycle | Backpressure |
| U33 | WebSocket protocol, `WebSocketDisconnect`, Redis consumer | Fan-out pattern | SSE vs WS |
| U34 | PostgreSQL aggregation queries | Time-series queries | Prometheus |
| U35 | `httpx.AsyncClient`, `TestClient` | `pytest-asyncio` modes | Contract testing |
| U36 | Vite, React hooks, TypeScript basics | Tailwind utility classes | Webpack internals |
| U37–U38 | `useState`, `useEffect`, fetch API | React Router | Redux |
| U39 | Browser WebSocket API, exponential backoff, custom hooks | `useReducer` | RxJS |
| U40–U41 | Component composition, conditional rendering | Prism.js API | React performance |
| U42 | OpenAI embedding API, async HTTP | Batching | Dimensionality reduction |
| U43 | Cosine similarity threshold, upsert patterns | Memory retrieval strategies | ColBERT |
| U44–U46 | Structlog configuration, JSONB queries | Log correlation | ELK stack |
| U47 | Security threat modelling, STRIDE | Docker security model | OWASP API Top 10 |
| U48 | End-to-end async test orchestration | Test isolation | Chaos engineering |
| U49 | GitHub Actions YAML syntax | Docker layer caching in CI | ArgoCD |
| U50–U52 | `statistics` module, async HTTP benchmarking | percentile math | k6 load testing |

---

# PHASE 4: MICRO-LEARNING MODULES

> One module per major unit cluster. Each follows: Objectives → Mental Model → Mistakes → Interview Insight → Resources (ranked by ROI).

---

## Module A: Async Python (for U02, U06, U14, U23, U25)

**Learning Objectives:** Understand the event loop, write correct async code, know when NOT to use async.

**Core Concepts:**
- An event loop is a single-threaded scheduler that switches between coroutines at `await` points
- `async def` makes a function return a coroutine object — it doesn't run until `await`ed
- `asyncio.gather()` runs multiple coroutines concurrently on ONE thread
- `run_in_executor()` offloads blocking code to a thread pool without blocking the loop
- `asyncio.timeout()` (3.11+) — wraps any awaitable with a deadline

**Mental Model:** Think of the event loop as a restaurant with one waiter. The waiter takes your order (starts a coroutine), goes to put it in (hits an `await`), then immediately goes to another table. When the kitchen is ready, the waiter comes back. Multiple tables are served "concurrently" — but the waiter is never in two places at once.

**Common Mistakes:**
- Calling a sync blocking function (e.g. `time.sleep()`, `requests.get()`) inside `async def` — this freezes ALL other coroutines
- Forgetting to `await` a coroutine — the code silently does nothing and returns a coroutine object
- Using `asyncio.run()` inside an already-running loop (use `await` or `create_task()` instead)
- Creating tasks with `asyncio.create_task()` and never awaiting them — they get cancelled on garbage collection

**Interview Insight:** "Async I/O is about waiting efficiently, not about parallelism. For CPU-bound work you need `multiprocessing` or `ProcessPoolExecutor`. The GIL means threads don't give you true parallelism for Python code."

**Resources (ranked by ROI):**
1. FastAPI docs > "Concurrency and async/await" — 20 minutes, covers 80% of what you need
2. Real Python: "Async IO in Python: A Complete Walkthrough" — best practical article
3. Python docs: `asyncio` — Event Loop, Tasks, Queues (reference when needed)
4. *Using Asyncio in Python* by Caleb Hattingh (O'Reilly) — read chapters 3–6 only
5. ArjanCodes on YouTube: "asyncio" playlist — visual explanations

---

## Module B: FastAPI Deep Dive (for U02, U28, U30–U34)

**Learning Objectives:** Build production-grade routes, middleware, dependency injection, WebSockets.

**Core Concepts:**
- FastAPI's `Depends()` system is pure dependency injection — each dependency is a callable that can itself have dependencies
- Middleware wraps every request/response — it runs before routing and after response
- `@asynccontextmanager` lifespan replaces `@app.on_event` — use it to manage DB pool and Redis connection lifecycle
- WebSocket endpoints use `await websocket.accept()` followed by a `receive`/`send` loop
- `BackgroundTasks` are for tiny async jobs post-response; `Celery` is for jobs that could take minutes

**Mental Model:** A FastAPI app is an ASGI application — a callable that receives scope/receive/send. FastAPI adds a router, dependency injection, and Pydantic validation on top. When you understand this, middleware, WebSockets, and lifespans all click.

**Common Mistakes:**
- Running Celery `.delay()` inside a route without `await` — this is correct (Celery is sync by default)
- Forgetting to add CORS middleware for the React frontend
- Using `response_model` incorrectly — the model determines what is serialised OUT, not what is accepted IN
- Catching `WebSocketDisconnect` at the wrong level — it should be inside the receive loop

**Interview Insight:** "FastAPI's key differentiator vs Flask is type-driven development. The request model, response model, and dependency injection are all validated at startup — you catch schema mismatches before hitting production."

**Resources (ranked by ROI):**
1. FastAPI official docs (fastapi.tiangolo.com) — read top to bottom, it's excellent
2. ArjanCodes "FastAPI Project Structure" on YouTube
3. FastAPI full example projects on GitHub: `fastapi/full-stack-fastapi-template`
4. Starlette docs — when you need to understand what's under the hood

---

## Module C: Docker Security & the Sandbox (for U12–U16)

**Learning Objectives:** Build a genuinely isolated execution environment, understand what each security flag does.

**Core Concepts:**
- **Namespaces:** Linux mechanism that isolates what a process can see (PID namespace = own process tree, network namespace = own network stack)
- **cgroups:** Linux mechanism that limits what a process can use (memory cgroup = 128MB hard limit)
- `--memory 128m --memory-swap 128m` = 128MB RAM, zero swap (prevents swap-based memory bombs)
- `--network none` = container has a loopback interface only, no external connectivity
- `--read-only` = root filesystem is mounted read-only; container cannot modify its own OS
- `--tmpfs /tmp:size=64m,noexec` = in-memory writable area, limited size, no executable files
- `--user 65534:65534` = run as `nobody`, no real system privileges
- `--no-new-privileges` = prevents `setuid` binaries from gaining elevated permissions
- **seccomp:** Secure Computing — a kernel filter that blocks specific system calls. Docker's default blocks 44+. A custom profile blocks more.
- `pids_limit=50` = container cannot have more than 50 processes (prevents fork bombs)

**Mental Model:** Think of each container as a prison with multiple walls. Network isolation = no phone. Read-only filesystem = no tools on the floor. Memory/CPU limits = how much air they breathe. seccomp = which prison activities (syscalls) are allowed. Running as nobody = no status or privileges inside.

**Common Mistakes:**
- Not removing containers after execution — they accumulate and exhaust disk
- Using `docker run(detach=False)` — this blocks the calling thread forever if the container hangs; always use `detach=True` + timeout logic
- Assuming `--network none` prevents all I/O — it doesn't block file I/O inside tmpfs
- Forgetting to test the timeout case — infinite loops are a guaranteed attack vector

**Interview Insight:** "The spec says 'defense in depth.' This means no single control is your only defence. Even if seccomp is misconfigured, the memory limit, network isolation, and read-only filesystem still apply. The attacker must defeat all layers, not just one."

**Resources (ranked by ROI):**
1. `docker-py` docs: `docker-py.readthedocs.io/en/stable/containers.html` — the actual API reference
2. Docker docs: "Runtime options with Memory, CPUs, and GPUs" — precise flag semantics
3. Julia Evans' "Linux containers" zine (wizardzines.com) — best 30-minute explainer of namespaces + cgroups
4. *Container Security* by Liz Rice — chapters 1–6; she's the foremost expert
5. Docker docs: "Seccomp security profiles" — with downloadable default profile to study

---

## Module D: LLM Integration + Structured Output (for U17–U21)

**Learning Objectives:** Call LLM APIs reliably, parse structured JSON output, handle failures gracefully.

**Core Concepts:**
- OpenAI's Chat Completions API: `messages = [{"role": "system", ...}, {"role": "user", ...}]`
- Structured output: either ask the model to return JSON-only (system prompt + `response_format={"type":"json_object"}`) or use OpenAI's tool/function calling for guaranteed schema
- Always validate LLM output with Pydantic — GPT-4o occasionally returns malformed JSON
- `tenacity` library: `@retry(wait=wait_exponential(multiplier=1, min=4, max=60), stop=stop_after_attempt(3))`
- Token tracking: `response.usage.prompt_tokens` + `response.usage.completion_tokens`
- Separate system prompt (persona + rules) from user prompt (per-call data) — never mix them

**Mental Model:** An LLM is a probabilistic text completer, not a database. When you need structured output, you're using prompt engineering to increase the probability of getting valid JSON. Your Pydantic model is the contract; `try/except ValidationError` is the fallback.

**Common Mistakes:**
- Embedding the entire error history as unstructured text → token waste; use a structured template
- Trusting `exit_code == 0` as success — the code might exit 0 but produce wrong output
- Not providing the plan to the coder prompt — the LLM will improvise and drift

**Interview Insight:** "The `error_history` injection is essentially the Reflexion paper (Shinn et al., 2023) applied to code generation. The agent uses verbal reinforcement — seeing its own prior failures — to improve on the next attempt. This is the mechanism behind most production AI coding tools."

**Resources (ranked by ROI):**
1. OpenAI API docs: "Chat Completions" + "Structured outputs" — read both
2. Tenacity docs: `tenacity.readthedocs.io` — 10 minutes
3. Reflexion paper (arXiv:2303.11366) — read the abstract + section 3 only
4. LangChain blog: "Building robust LLM outputs" — practical patterns even if not using LangChain

---

## Module E: Agent State Machine (for U22, U25)

**Learning Objectives:** Design a robust state machine that handles failures cleanly.

**Core Concepts:**
- A state machine has: states, transitions, events that trigger transitions, guards (conditions on transitions)
- Your agent states: PENDING → PLANNING → CODING → EXECUTING → EVALUATING → DEBUGGING (loop back to CODING) or COMPLETED/FAILED
- Terminal states: COMPLETED, FAILED — once here, the task cannot change state
- Error history accumulation: `error_history: list[ExecutionError]` grows across retries; the coder sees all prior failures
- Event publication: every transition should produce an observable event (for WebSocket streaming and audit)
- Idempotency: the agent should handle being run twice on the same task without corrupting state

**Mental Model:** The agent loop is a `for attempt in range(max_retries)` with a `return` on success and a `break` on exhaustion. The sophistication is in what you pass to each LLM call: the full error history gives the coder "memory" of what it tried and why it failed.

**Common Mistakes:**
- Not enforcing `max_retries` — leads to infinite loops and runaway LLM costs
- Swallowing exceptions silently during state transitions — the task gets stuck in a non-terminal state
- Not persisting `error_history` between retries (if the worker restarts, history is lost)

**Interview Insight:** "I deliberately avoided using LangChain or AutoGPT frameworks. Writing the state machine from scratch means I can explain every line in an interview. Framework users often can't explain what happens when their agent hits a rate limit or a timeout."

**Resources (ranked by ROI):**
1. The agent loop pseudocode in your spec (Part 6) — this IS the implementation
2. Reflexion paper abstract (arXiv:2303.11366) — one page that explains the paradigm
3. "Building LLM applications for production" — Chip Huyen's blog post
4. ReAct paper (arXiv:2210.03629) — skim section 2 only

---

## Module F: Redis Pub/Sub + WebSocket Streaming (for U23, U32, U33)

**Learning Objectives:** Build a real-time event fanout system from scratch.

**Core Concepts:**
- **Redis Pub/Sub:** publishers send messages to a named channel; subscribers receive all messages published while connected. Not persisted. Not for reliable delivery — for real-time fanout.
- **Fan-out pattern:** one agent publishes to one channel; many WebSocket clients subscribe and each receives the same message
- **Connection lifecycle:** WebSocket connects → server subscribes to Redis → agent publishes → Redis → server → WebSocket. On disconnect, unsubscribe from Redis.
- `aioredis` `pubsub.subscribe(channel)` returns an async generator; iterate it to receive messages
- `ConnectionManager` maps `task_id → set[WebSocket]`; `broadcast_to_task` iterates the set

**Mental Model:** Redis Pub/Sub is a radio broadcast, not a mail system. The station (agent) broadcasts on a frequency (channel). Everyone tuned in (WebSocket clients) hears it simultaneously. No one gets a replay if they tune in late. (That's why you also store events in PostgreSQL — for the "I just connected, show me history" case.)

**Common Mistakes:**
- Blocking the async event loop with a synchronous Redis subscription read
- Not handling `WebSocketDisconnect` — disconnected clients stay in the set and cause broadcast errors
- Forgetting that Pub/Sub messages are lost if no subscriber is connected when they're published (use DB for history)

**Interview Insight:** "The pub/sub architecture decouples the agent worker from the WebSocket server. The agent doesn't know how many clients are watching, and the WebSocket server doesn't care about agent implementation details. This is why Redis pub/sub is used here instead of direct function calls."

**Resources (ranked by ROI):**
1. Redis docs: "Pub/Sub" — official, concise: redis.io/docs/manual/pubsub
2. `aioredis` docs: `aioredis.readthedocs.io` — specifically the PubSub section
3. FastAPI docs: "WebSockets" — official example with `ConnectionManager`
4. "How Discord scaled to millions of concurrent users" (engineering blog) — shows pub/sub at scale

---

## Module G: pgvector + RAG Memory (for U10, U24, U42–U44)

**Learning Objectives:** Store and retrieve embeddings, understand when vector search is useful.

**Core Concepts:**
- **Embeddings:** numerical representations of text in high-dimensional space (1536 dimensions for `text-embedding-3-small`). Semantically similar text → vectors close in space.
- **Cosine similarity:** measures angle between vectors. Range: –1 to 1. Higher = more similar. `SELECT ... ORDER BY embedding <=> $1 LIMIT k` in pgvector.
- `CREATE INDEX ON memories USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)` — approximate nearest-neighbour index, much faster than exact search at scale
- **RAG (Retrieval-Augmented Generation):** retrieve relevant past examples → inject into LLM prompt → better output without retraining
- Memory deduplication: if a new task has cosine similarity > 0.98 to an existing memory, skip storing it

**Mental Model:** The embedding is a "semantic address" in 1536-dimensional space. Similar tasks cluster near each other. The vector search is finding your nearest neighbours at that address. The IVFFlat index divides space into `lists` buckets so you only search the relevant neighbourhood.

**Common Mistakes:**
- Forgetting to call `CREATE EXTENSION IF NOT EXISTS vector` in the init SQL
- Not using an index — the default `<=>` operator does sequential scan (O(n) on every query)
- Storing embeddings as JSON arrays instead of the native `vector` type
- Embedding the code itself instead of the task description — task description is what you'll query with

**Interview Insight:** "I chose pgvector over Pinecone because I already had PostgreSQL for relational data. At my current scale (< 100K tasks), pgvector's IVFFlat index gives sub-10ms retrieval, which is well within budget. The operational cost of a separate vector database is not justified unless you have millions of vectors."

**Resources (ranked by ROI):**
1. pgvector GitHub README — everything you need: github.com/pgvector/pgvector
2. OpenAI docs: "Embeddings" — explains the API and dimensions
3. "What are embeddings?" — OpenAI cookbook article (cookbook.openai.com)
4. Supabase blog: "pgvector in production" — real-world patterns

---

# PHASE 5: BUILD TASKS (Detailed Task Cards)

---

## Task Card: U01 — Project Scaffold

**Exact Task:** Create the directory structure, `pyproject.toml` with all dependencies pinned, `docker-compose.yml` with Postgres 16 + pgvector + Redis 7, `Makefile`, `.env.example`, `.gitignore`.

**docker-compose.yml must include:**
```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_DB: agent_db
      POSTGRES_USER: agent
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./scripts/init.sql:/docker-entrypoint-initdb.d/init.sql
  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
```

**Deliverables:** Running `docker-compose up -d` starts postgres + redis; `docker-compose ps` shows both healthy.

**Acceptance Criteria:**
- `docker-compose up -d` exits cleanly
- `psql -h localhost -U agent -d agent_db -c "SELECT 1"` succeeds
- `redis-cli ping` returns `PONG`
- `.env` is NOT committed; `.env.example` IS committed with placeholder values

**Manual Tests:** Run the two commands above.

**Stretch:** Add `make dev` that starts services AND runs the FastAPI server with auto-reload.

---

## Task Card: U13 — DockerExecutor Core

**Exact Task:** Implement `_run_code_sync(code: str, timeout_s: int) -> ExecutionResult` in `src/execution/docker_executor.py`.

**The function must:**
1. Create (not run) a container with all security options
2. Start it with the code as `["python", "-c", code]`
3. Wait for it with a timeout
4. If timeout exceeded: stop the container, return `ExecutionResult(timed_out=True)`
5. Capture stdout/stderr from `container.logs(stdout=True, stderr=True)`
6. Remove the container in `finally`
7. Return `ExecutionResult` with all fields populated

**Deliverables:** `docker_executor.py` file, `sandbox.Dockerfile` built as `agent-sandbox:latest`.

**Acceptance Criteria (literal tests you run in a Python shell):**
```python
executor = DockerExecutor()
r = executor._run_code_sync("print(2+2)", timeout_s=10)
assert r.stdout.strip() == "4" and r.exit_code == 0

r = executor._run_code_sync("while True: pass", timeout_s=3)
assert r.timed_out is True

r = executor._run_code_sync("import urllib.request; urllib.request.urlopen('http://google.com')")
assert r.exit_code != 0  # No network
```

**Manual Tests:** Run the three asserts above in a Python shell.

**Stretch:** Capture `container.stats()` before removal and add `cpu_percent` and `memory_usage_bytes` to `ExecutionResult`.

---

## Task Card: U25 — AgentOrchestrator

**Exact Task:** Implement `AgentOrchestrator.run(task_id: str)` exactly as the pseudocode in Part 6 of the spec. Every state transition must: (a) update the database, (b) publish to Redis, (c) log with structlog.

**Deliverables:** `src/agent/orchestrator.py`, all imported services as constructor parameters (dependency injection).

**Acceptance Criteria:**
```python
# In a pytest-asyncio test:
# 1. Create a task in the DB with status PENDING
# 2. Run orchestrator with LLMServiceMock returning valid plan + code
# 3. DockerExecutor mock returns ExecutionResult(stdout="55", exit_code=0)
# 4. LLMServiceMock evaluator returns Evaluation(success=True)
task = await task_repo.get_by_id(task_id)
assert task.status == "COMPLETED"
assert "55" in task.final_output

# 5. agent_runs table has events: PLANNING_STARTED, PLAN_GENERATED,
#    CODING_STARTED, CODE_GENERATED, EXECUTION_STARTED,
#    EXECUTION_COMPLETED, EVALUATION_COMPLETED, TASK_COMPLETED
events = await agent_run_repo.list_by_task_id(task_id)
event_types = [e.event_type for e in events]
assert "TASK_COMPLETED" in event_types
```

**Manual Tests:** Run `make migrate && python -m pytest tests/unit/test_agent_loop.py -v`

**Stretch:** Add a circuit breaker that marks the task FAILED immediately if the LLM API is down (3 consecutive 5xx errors).

---

## Task Card: U33 — WebSocket Endpoint

**Exact Task:** Implement `@router.websocket("/ws/tasks/{task_id}")` in `src/api/websockets.py`. The handler must: accept the connection, subscribe to Redis, enter a receive loop that forwards Redis messages to the WebSocket, handle disconnect.

**Key pattern:**
```python
@router.websocket("/ws/tasks/{task_id}")
async def agent_stream(websocket: WebSocket, task_id: str):
    await manager.connect(websocket, task_id)
    pubsub = await event_bus.subscribe(f"agent:{task_id}:events")
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                await websocket.send_text(message["data"])
    except WebSocketDisconnect:
        manager.disconnect(websocket, task_id)
    finally:
        await pubsub.unsubscribe()
```

**Deliverables:** Working WebSocket endpoint, tested manually with `websocat`.

**Acceptance Criteria:**
```bash
# Terminal 1: Connect WebSocket
websocat ws://localhost:8000/ws/tasks/TASK_ID

# Terminal 2: Submit task
curl -X POST http://localhost:8000/api/tasks \
  -H "X-API-Key: your-key" \
  -d '{"description": "print the sum of 1 to 100"}'

# Expected: Terminal 1 streams JSON events in real time
```

**Stretch:** Send the last 10 historical events from PostgreSQL to the client immediately on connect (before Redis events).

---

# PHASE 6: DAILY EXECUTION MODE

> At 70–80 hrs/week, you have ~11 hrs/day. This schedule is aggressive but achievable.

---

## Week 1 — Foundation & Data Layer (77 hrs)

### Day 1 (Mon) — ~10 hrs
**Goal:** Repo exists, services running, health check works  
**Units:** U01, U02, U03  
**Learn:** Docker Compose basics, FastAPI lifespan, pydantic-settings (1 hr reading max)  
**Resources:** FastAPI docs "First Steps" + "Bigger Applications"; Docker Compose quickstart  
**Coding Tasks:** Create repo, write docker-compose.yml, main.py with health check, config.py  
**Deliverables:** `curl localhost:8000/health` returns `{"status":"ok","db":"ok","redis":"ok"}`  
**Git commit:** `feat: project scaffold with health check`

### Day 2 (Tue) — ~11 hrs
**Goal:** Database schema exists and is migrated  
**Units:** U04, U05  
**Learn:** Alembic init + migration syntax, asyncpg column types (1.5 hrs)  
**Resources:** Alembic tutorial (alembic.sqlalchemy.org) — "Create Migration Environment" + "Running Migrations"  
**Coding Tasks:** `alembic init alembic`, write 6 migration files, `alembic upgrade head`  
**Deliverables:** All 6 tables exist in Postgres; `\dt` shows them all  
**Git commit:** `feat: database schema with all 6 tables`

### Day 3 (Wed) — ~11 hrs
**Goal:** asyncpg pool + base repository working  
**Units:** U06, U07  
**Learn:** asyncpg parameterized queries, connection pool (1 hr)  
**Resources:** asyncpg docs "Connection Pool" section  
**Coding Tasks:** `src/db.py` with pool, `BaseRepository`, `UserRepository`  
**Deliverables:** `UserRepository.create_user()` inserts a row; unit test passes  
**Git commit:** `feat: asyncpg pool and user repository`

### Day 4 (Thu) — ~11 hrs
**Goal:** Task + execution repositories done  
**Units:** U08, U09  
**Coding Tasks:** `TaskRepository`, `ExecutionRepository`, `AgentRunRepository`  
**Deliverables:** Can create a task, update its status, retrieve by ID  
**Git commit:** `feat: task, execution, agent_run repositories`

### Day 5 (Fri) — ~11 hrs
**Goal:** pgvector memory repository working  
**Units:** U10  
**Learn:** pgvector extension, cosine distance, IVFFlat index (1.5 hrs)  
**Resources:** pgvector README on GitHub — read entirely  
**Coding Tasks:** `MemoryRepository` with `store()` and `find_similar()`; run `EXPLAIN ANALYZE` on the query  
**Deliverables:** Store a fake embedding, retrieve it with cosine query, index created  
**Git commit:** `feat: pgvector memory repository`

### Day 6 (Sat) — ~11 hrs
**Goal:** All repository tests passing  
**Units:** U11  
**Coding Tasks:** Write 20+ pytest-asyncio tests for all repos  
**Deliverables:** `make test` shows all green; >80% coverage on repos  
**Git commit:** `test: repository layer — 20+ unit tests`

### Day 7 (Sun) — Review & Buffer (6 hrs)
**Goal:** Review the week's code, refactor anything messy, read ahead into Module C (Docker)  
**No new units.** Fix any failing tests. Write any docstrings you skipped.

---

## Week 2 — Secure Execution Engine (77 hrs)

### Day 8 (Mon) — ~8 hrs
**Goal:** Sandbox image exists and runs Python  
**Units:** U12  
**Learn:** Dockerfile syntax, multi-stage builds, image hardening (1 hr)  
**Resources:** Docker docs "Best practices for writing Dockerfiles"  
**Coding Tasks:** Write `sandbox.Dockerfile`, build it: `docker build -f sandbox.Dockerfile -t agent-sandbox:latest .`  
**Deliverables:** `docker run --rm agent-sandbox:latest python -c "print('ok')"` prints `ok`  
**Git commit:** `feat: hardened sandbox Docker image`

### Day 9–10 (Tue–Wed) — ~22 hrs
**Goal:** DockerExecutor fully implemented  
**Units:** U13, U14  
**Learn:** docker-py SDK, cgroups, `run_in_executor` (2 hrs)  
**Resources:** docker-py docs "containers.run" + Module C above  
**Coding Tasks:** `DockerExecutor._run_code_sync()`, async wrapper, timeout logic  
**Deliverables:** The 3 acceptance criteria tests from U13 pass  
**Git commit:** `feat: docker executor with resource limits and timeout`

### Day 11 (Thu) — ~11 hrs
**Goal:** seccomp profile applied  
**Units:** U15  
**Learn:** Linux syscalls, seccomp profiles (1.5 hrs)  
**Resources:** Docker docs "Seccomp security profiles" + default profile JSON  
**Coding Tasks:** Write `seccomp_profile.json`, apply to executor, verify with `docker inspect`  
**Deliverables:** `docker inspect <container>` shows seccomp profile applied  
**Git commit:** `feat: custom seccomp profile for sandbox`

### Day 12 (Fri) — ~11 hrs
**Goal:** 15 executor tests all passing  
**Units:** U16  
**Coding Tasks:** Write all 15 tests including timeout, memory bomb, fork bomb, network attempt  
**Deliverables:** `pytest tests/unit/test_docker_executor.py -v` all green  
**Git commit:** `test: docker executor — 15 security tests`

### Day 13–14 (Sat–Sun) — LLM Service Start (~10 hrs)
**Goal:** LLM models + prompt templates done  
**Units:** U17, U18  
**Coding Tasks:** Define Pydantic models, write all 3 prompt templates  
**Git commit:** `feat: pydantic output models and prompt templates`

---

## Week 3 — LLM Service + Agent Loop (77 hrs)

### Day 15–16 (Mon–Tue) — ~22 hrs
**Goal:** LLM service fully implemented and mocked  
**Units:** U19, U20, U21  
**Learn:** OpenAI API, tenacity (1 hr)  
**Resources:** OpenAI API reference "Chat Completions" + tenacity docs  
**Coding Tasks:** `LLMService`, `LLMServiceMock`, 8 tests  
**Deliverables:** Real GPT-4o call works; mock passes all 8 tests  
**Git commit:** `feat: LLM service with retry logic and mock`

### Day 17 (Wed) — ~11 hrs
**Goal:** State machine + EventBus done  
**Units:** U22, U23  
**Learn:** Redis Pub/Sub, async generators (1 hr)  
**Resources:** Redis pub/sub docs, aioredis docs  
**Coding Tasks:** `TaskStatus` enum + transitions, `EventBus.publish()` + `subscribe()`  
**Git commit:** `feat: state machine and Redis event bus`

### Day 18 (Thu) — ~11 hrs
**Goal:** MemoryService complete  
**Units:** U24  
**Coding Tasks:** Wire embedding + pgvector: `store()` and `retrieve()`  
**Deliverables:** Store a task embedding, query by description, get it back  
**Git commit:** `feat: memory service with pgvector retrieval`

### Day 19–20 (Fri–Sat) — ~22 hrs
**Goal:** AgentOrchestrator full loop working  
**Units:** U25  
**Coding Tasks:** Full implementation of `AgentOrchestrator.run()` — the hardest unit  
**Deliverables:** With mocked LLM and mock Docker, the acceptance criteria test passes  
**Git commit:** `feat: agent orchestrator — full plan-code-execute-evaluate loop`

### Day 21 (Sun) — Celery + Agent Tests (~10 hrs)
**Goal:** Worker integrated, 10 loop tests passing  
**Units:** U26, U27  
**Coding Tasks:** Celery worker, 10 agent loop tests  
**Git commit:** `feat: celery worker + test: agent loop 10 tests`

---

## Week 4 — API Layer + First E2E Test (77 hrs)

### Day 22 (Mon) — ~8 hrs
**Goal:** Auth middleware working  
**Units:** U28  
**Learn:** bcrypt, FastAPI `Depends()` (1 hr)  
**Coding Tasks:** `AuthMiddleware`, bcrypt key hashing, `get_current_user` dependency  
**Git commit:** `feat: API key authentication middleware`

### Day 23 (Tue) — ~11 hrs
**Goal:** Rate limiting working  
**Units:** U29  
**Learn:** Redis sorted sets (ZADD/ZRANGEBYSCORE) — 30 mins  
**Coding Tasks:** Sliding window rate limiter, return 429 after 10/hour  
**Git commit:** `feat: Redis sliding window rate limiter`

### Day 24 (Wed) — ~11 hrs
**Goal:** Task submission endpoint works end-to-end  
**Units:** U30, U31  
**Coding Tasks:** POST + GET endpoints, wire Celery call  
**Deliverables:** `curl -X POST localhost:8000/api/tasks ...` returns task_id  
**Git commit:** `feat: task submission and query endpoints`

### Day 25 (Thu) — ~11 hrs
**Goal:** WebSocket streaming works  
**Units:** U32, U33  
**Coding Tasks:** `ConnectionManager`, WebSocket endpoint  
**Deliverables:** `websocat ws://localhost:8000/ws/tasks/ID` streams events from the agent  
**Git commit:** `feat: WebSocket streaming with Redis pub/sub`

### Day 26 (Fri) — ~11 hrs
**Goal:** Metrics endpoint + integration tests  
**Units:** U34, U35  
**Coding Tasks:** `/api/metrics`, 5 integration tests  
**Git commit:** `feat: metrics endpoint + test: API integration tests`

### Day 27–28 (Sat–Sun) — FIRST FULL END-TO-END TEST
**Goal:** Submit a real task, watch it complete  
**What to do:** Start all services (`make dev`). Submit "print the sum of 1 to 100" via curl. Open `websocat` in another terminal. Watch the events stream. Check the database for the result.  
**This is your MVP.** If this works, you have a resume-worthy project.  
**Git commit:** `feat: MVP complete — end-to-end task pipeline working`

---

## Week 5 — React Dashboard (77 hrs)

### Day 29–30 (Mon–Tue) — ~22 hrs
**Goal:** React app scaffolded + task list + submit form  
**Units:** U36, U37, U38  
**Learn:** Vite + React + Tailwind setup, useState/useEffect (1 hr)  
**Git commit:** `feat: React dashboard scaffold with task list`

### Day 31–32 (Wed–Thu) — ~22 hrs
**Goal:** WebSocket hook + live event log  
**Units:** U39, U40  
**Coding Tasks:** `useAgentStream.ts`, `AgentEventLog.tsx`, `CodeViewer.tsx`  
**Git commit:** `feat: WebSocket hook and live agent event log`

### Day 33–34 (Fri–Sat) — ~22 hrs
**Goal:** Task detail page working end-to-end in the UI  
**Units:** U41  
**Deliverables:** Can submit a task in the browser, watch the log stream, see final result  
**Git commit:** `feat: task detail page with live streaming`

### Day 35 (Sun) — Polish & Buffer
Responsive design tweaks, error states, loading skeletons. No new units.

---

## Week 6 — Memory Subsystem (55 hrs — lighter week)

### Day 36–37 (Mon–Tue) — ~20 hrs
**Goal:** Embedding service + MemoryService fully integrated into agent loop  
**Units:** U42, U43  
**Coding Tasks:** `embedding.py`, wire `MemoryService` into `AgentOrchestrator`  
**Deliverables:** Run same task twice; DB shows memory stored; second run's plan references it  
**Git commit:** `feat: embedding service and RAG memory integrated into agent`

### Day 38 (Wed) — ~8 hrs
**Goal:** Memory endpoint + 6 tests  
**Units:** U44  
**Git commit:** `feat: memory debug endpoint + test: 6 memory tests`

### Day 39–40 (Thu–Fri) — Structured Logging
**Units:** U45, U46  
**Coding Tasks:** Replace all logging with structlog, add request audit log  
**Git commit:** `feat: structlog structured logging and audit trail`

### Day 41–42 (Sat–Sun) — Security document
**Units:** U47  
**Coding Tasks:** Write SECURITY.md — 10-item threat model  
**Git commit:** `docs: SECURITY.md threat model`

---

## Week 7 — Hardening + Testing (77 hrs)

### Day 43–44 (Mon–Tue) — ~20 hrs
**Goal:** Full E2E integration test  
**Units:** U48  
**Coding Tasks:** `test_agent_e2e.py` — submit real Fibonacci task, verify `55` in output  
**Git commit:** `test: end-to-end integration test with real LLM`

### Day 45–46 (Wed–Thu) — ~20 hrs
**Goal:** Test coverage > 70%, fix gaps  
**Review all existing tests. Add missing cases. Run `pytest --cov=src --cov-report=html`.**  
**Git commit:** `test: coverage above 70%`

### Day 47–49 (Fri–Sun) — Security hardening pass
Review all Docker executor flags. Try to break your own sandbox (network, memory bomb, fork bomb). Fix any gaps found.  
**Git commit:** `security: hardening review pass`

---

## Week 8 — Polish & Ship (55 hrs)

### Day 50–51 (Mon–Tue) — CI Pipeline + Benchmarks
**Units:** U49, U50  
**Coding Tasks:** GitHub Actions YAML, `benchmark.py`, run and record real numbers  
**Git commit:** `ci: GitHub Actions pipeline` + `docs: BENCHMARKS.md with real numbers`

### Day 52–53 (Wed–Thu) — README + Architecture Diagram
**Units:** U51  
**Coding Tasks:** Draw architecture diagram (Excalidraw), write README, record demo GIF  
**Git commit:** `docs: README with architecture diagram and demo GIF`

### Day 54–55 (Fri–Sat) — Seed Script + Final QA
**Units:** U52  
**Final checklist from spec Part 11:**
- [ ] `docker-compose up` works from fresh clone
- [ ] No secrets in git
- [ ] All tests pass
- [ ] CI green
- [ ] Demo GIF recorded
- [ ] Benchmarks table filled with real numbers
- [ ] SECURITY.md has 10 threats
**Git commit:** `release: v1.0.0 — project complete`

### Day 56 (Sun) — Pin to GitHub profile, update resume

---

# PHASE 7: INTERACTIVE MENTOR MODE

When you say **"Start Unit X"**, I will:

1. **Teach** only the concepts needed for that unit — nothing else
2. **Explain** using intuition, analogies, and concrete examples
3. **Give** you the top 2–3 resources ranked by ROI
4. **Quiz** you with 2–3 questions before you write code
5. **Give** you the exact coding task and acceptance criteria
6. **Review** your implementation plan if you share it
7. **Debug** issues if you paste failing code or error messages
8. **Not reveal** future units unless you ask

**Example commands:**
- `"Start Unit U13"` → I teach Docker executor, quiz you, give you the coding task
- `"I'm stuck on U25, here's my code: [paste]"` → I debug it
- `"U33 quiz"` → I quiz you before you write the WebSocket code

---

# PHASE 8: ANTI-TUTORIAL RULES (Your Operating Principles)

**Always apply these:**

1. **Build first, understand later** — write the code, run it, THEN read the docs for the parts that confused you
2. **One unit at a time** — don't read ahead; let the problem teach you what you need
3. **Acceptance criteria are law** — don't move to the next unit until the current unit's criteria are met
4. **Errors are teachers** — before asking for help, read the full traceback and search the exact error message
5. **Commit every unit** — your Git log is your progress tracker and your interview evidence
6. **No framework magic** — when LangChain or AutoGPT would "solve" something, do it yourself first; understand the mechanism
7. **Test what you fear** — the tests you're tempted to skip (timeout, memory bomb, network isolation) are the most important ones
8. **Run the real thing** — don't just pass tests; manually test each major feature end-to-end before calling it done

**Anti-patterns to avoid:**
- Watching a 4-hour course before writing one line of code
- Reading the entire Pydantic docs before using Pydantic
- Perfecting the UI before the backend works
- Adding features before fixing test failures
- Abstracting code before you've written it twice

---

# APPENDIX: RESUME BULLET TEMPLATES

Fill in your actual measured numbers from `benchmark.py`:

> Engineered a fully autonomous AI coding agent with a Plan→Code→Execute→Evaluate→Debug retry loop, achieving **[X]%** task success rate across 3 automated retry attempts with no human intervention

> Implemented defense-in-depth container sandboxing: custom seccomp profile blocking **280+** syscalls, 128MB memory cgroups, PID limits, read-only filesystems, and `--network none` isolation; documented 10-item threat model with residual risk analysis

> Designed real-time WebSocket streaming using Redis Pub/Sub fan-out: **[N]** concurrent WebSocket clients receive agent events in **<[X]ms** latency from a single Celery worker

> Built vector-based persistent memory with pgvector (OpenAI text-embedding-3-small, 1536d); retrieves top-3 relevant past solutions via cosine similarity in **<8ms** at p99

> Implemented Redis sliding window rate limiting (**10 req/hr per user**) and bcrypt API key authentication; structured audit trail logs every action with trace_id to PostgreSQL

---

# APPENDIX: INTERVIEW QUESTION BANK

When asked about this project, answer using the following structure: **What** (what does it do), **Why** (why this approach), **Tradeoff** (what you considered and rejected).

**Q: Walk me through the project.**  
→ See Part 10 of the spec — the 4-sentence answer is already written there. Memorise it.

**Q: Why Celery instead of asyncio background tasks?**  
→ FastAPI background tasks run in the same process; if the server restarts, the task is lost. Celery persists tasks in Redis, so a worker restart just picks up where it left off. The tradeoff is operational complexity — you need to run a separate worker process.

**Q: How does your agent avoid repeating the same mistake?**  
→ The `error_history` list. Every retry passes all prior failures — code, stdout, stderr, exit code, and LLM evaluator diagnosis — to the next code generation call. The prompt explicitly says "Attempt N of 3. Previous attempt failed because X. Fix it." This is the Reflexion paper's verbal reinforcement applied to code generation.

**Q: Why pgvector instead of Pinecone or ChromaDB?**  
→ Already in PostgreSQL, so no additional infrastructure. At my scale (< 100K tasks), IVFFlat index gives sub-10ms retrieval. The operational cost of a separate vector service is not justified. Tradeoff: pgvector is less scalable than dedicated vector DBs at very large scale, and has fewer ANN algorithm options.

**Q: What happens if the Docker executor host goes down?**  
→ Tasks in-flight fail. The Celery task raises an exception, the agent loop catches it, and the task is marked FAILED with an "executor unavailable" message. Future tasks queue up in Redis. On executor recovery, Celery workers pick up queued tasks. In production, you'd run multiple executor hosts behind a task router.

---

*Follow this roadmap unit by unit. Say "Start Unit U01" when you're ready to begin.*