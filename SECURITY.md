# Security, Reliability & AI Governance — InsightPulse AI

## 1. Input Validation & Upload Hardening

- **Strict Pydantic v2 Schemas:** Every API payload, query parameter, and filter object is validated via typed Pydantic v2 models (`app/schemas.py`) and Zod schemas on the frontend (`src/types/api.ts`).
- **File Type & Size Enforcement:** `POST /api/v1/reviews/import` enforces a strict `.csv` / `.json` file extension allowlist and a configurable size ceiling (`MAX_UPLOAD_SIZE_MB=50`), returning HTTP `400` or `413` on violation.
- **Parameterized SQLAlchemy 2.0 Queries:** All database operations use parameterized SQLAlchemy ORM expressions. Raw string interpolation in SQL is strictly prohibited.

## 2. Secret Management & Environment Isolation

- **Zero Hardcoded Secrets:** All database credentials, API keys (`OPENAI_API_KEY`), and tokens are loaded from environment variables via `pydantic-settings` (`app/config.py`).
- **Frontend Secret Isolation:** No LLM API keys or database credentials are exposed in frontend bundles or `VITE_*` client variables; all AI and database calls execute server-side through FastAPI.

## 3. Rate Limiting, Timeouts & Cost Controls

- **Per-IP Rate Limiting Middleware:** Protects all `/api/v1/*` endpoints against abuse with a sliding-window rate limiter (`RATE_LIMIT_REQUESTS_PER_MINUTE=180`), returning HTTP `429` when exceeded.
- **LLM Timeout & Token Caps:** Outbound OpenAI-compatible HTTP calls enforce `LLM_TIMEOUT_SECONDS=30` and `LLM_MAX_TOKENS_PER_REQUEST=1200` with automatic fallback to the deterministic grounded baseline if an external provider is unreachable.
- **Security Headers:** Middleware attaches `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `X-Process-Time-Ms` to every response.

## 4. Synthetic Data & AI Transparency Governance

- **No Real Company Affiliation:** All pre-seeded data is synthetic (`SYNTHETIC_SEED=42`) and contains zero private customer PII.
- **Explicit Demo Mode Labeling:** When running without external paid LLM credentials, both the API (`/api/v1/health`, `/api/v1/copilot/query`) and the UI header banner explicitly display **Portfolio Demonstration Mode** and attribute classifications to `heuristic_baseline_v1` and `demo_grounded_rag_synthesizer`.
