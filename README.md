# InsightPulse AI — Voice of Consumer Customer Intelligence Platform

> **Independent Portfolio Disclaimer:**
> **InsightPulse AI** is an independent conceptual software engineering & AI portfolio project demonstrating enterprise Voice of Consumer (VoC) analytics, Retrieval-Augmented Generation (RAG), NLP topic clustering, and LLM evaluation. It is **not** affiliated with Honasa, Mamaearth, or any real-world consumer brand. All pre-seeded brands (`LuminaGlow Botanicals`, `HydraPure DermLabs`, `VerdantRoots Personal Care`, `AuraVeda Benchmarks`), SKUs, and 10,250+ customer reviews are deterministically generated synthetic data (`SYNTHETIC_SEED=42`) clearly labeled throughout the UI and exports.

---

## 1. Core Capabilities

1. **Multi-Source Data Ingestion Engine (`/data`)**
   - Supports UTF-8 CSV and JSON file uploads up to 50 MB, deterministic 10,250+ synthetic review seed corpus, and extensible external source adapters.
   - Interactive column mapping across 12 canonical schema attributes (`review_id`, `product_id`, `product_name`, `brand`, `rating`, `review_text`, `review_date`, `platform`, `verified_purchase`, `helpful_votes`, `category`, `language`).
   - Dry-run validation preview, SHA-256 content-hash duplicate detection, invalid record rejection reporting, and 1-click downloadable rejected records CSV with row-level reasons.
2. **Customer Sentiment Engine (`/sentiment`)**
   - Classifies every review into **Positive**, **Negative**, **Neutral**, or **Mixed**.
   - Dual-provider architecture: explainable baseline classifier (`heuristic_baseline_v1` with domain lexicon, negation handling such as `"no irritation"`, and contrast detection) for Demo Mode, and OpenAI-compatible structured LLM classification (`openai_compatible_llm`) for Live AI Mode.
   - Never silently labels heuristic predictions as LLM predictions; every record persists `provider`, `model_name`, `confidence`, `analyzed_at`, and `rating_discrepancy` flags.
3. **Topic Extraction, Issue Detection & Admin Taxonomy Studio (`/topics`)**
   - Extracts 9 core consumer topics (**Packaging Quality**, **Product Leakage**, **Product Fragrance**, **Skin Irritation**, **Product Effectiveness**, **Texture & Consistency**, **Pricing & Value**, **Delivery Experience**, **Ingredient Preferences**).
   - Computes keyword/phrase extraction, issue flags (`is_issue`), topic sentiment, monthly trend velocity, and product-level defect comparisons.
   - Includes a live **Administrator Topic Taxonomy & Alias Editor** (`PUT /api/v1/topics/definitions/{topic_code}`) and full traceability drill-down into underlying review records.
4. **Hybrid `pgvector` RAG Customer Intelligence Copilot (`/copilot`)**
   - Genuine 10-step Retrieval-Augmented Generation workflow combining PostgreSQL `pgvector` 64-dimensional semantic similarity (`<=>` cosine distance), lexical BM25-style keyword/topic scoring, metadata filtering, and hybrid reranking.
   - Returns structured responses containing **Executive Summary**, **Key Findings**, strictly separated **Observed Facts** vs. **Suggested Business Actions**, **Supporting Evidence Records**, clickable `[REV-XXXXX]` citations, **Confidence / Evidence-Strength Score**, and **Insufficient Evidence Guardrails** (refusing to hallucinate when queried on unsupported concepts).
5. **Business Insights Engine & Executive Reports (`/reports`)**
   - Product satisfaction rankings, emerging 30-day complaint spike detection, quality defect density per 100 reviews, portfolio vs. competitor benchmark comparisons, and structured insight cards.
   - Generates multi-page **Executive PDF Reports** (`/api/v1/reports/pdf`) and **Filtered CSV Exports** (`/api/v1/reports/csv`).
6. **LLM & RAG Evaluation Lab (`/evaluations`)**
   - Versioned benchmark dataset (`eval-voc-v1.0`) covering product root-cause queries, packaging complaints, multi-product comparisons, and adversarial unsupported-claim guardrails (`EVAL-07-UNSUPPORTED`, `EVAL-08-UNSUPPORTED`).
   - Measures **Retrieval Precision**, **Retrieval Recall**, **Citation Correctness**, **Groundedness**, **Answer Relevance**, **Unsupported Claim Rate**, and **Response Latency** across prompt versions (`v1.0-grounded-strict`, `v1.1-executive-concise`, `v1.2-root-cause-analytic`).

---

## 2. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite 6, Tailwind CSS 3, Recharts, TanStack Query v5, React Router v6, Zod, Lucide Icons |
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Pandas, NumPy, HTTPX, FPDF2 |
| **Database & Vector Search** | PostgreSQL 16 + `pgvector` (`Vector(64)` column & cosine distance indexing) |
| **Quality & Testing** | Pytest, Vitest, React Testing Library, Playwright E2E, Ruff, MyPy, ESLint, Prettier, Docker Compose |

---

## 3. Quick Start (Docker Compose)

```bash
# 1. Clone or open the monorepo directory
cd insightpulse-ai

# 2. Copy environment configuration
cp .env.example .env

# 3. Build and launch PostgreSQL (pgvector), FastAPI Backend, and React Frontend
docker compose up --build -d
```

- **Frontend Application:** `http://localhost:5173`
- **FastAPI REST API & Swagger Docs:** `http://localhost:8095/docs`
- **Health Endpoint:** `http://localhost:8095/api/v1/health`

---

## 4. Local Development Setup

### Backend (FastAPI + PostgreSQL `pgvector`)

```bash
# Start PostgreSQL 16 with pgvector
docker compose up -d db

cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\alembic upgrade head
.\.venv\Scripts\python -m app.seed
.\.venv\Scripts\uvicorn app.main:app --host 0.0.0.0 --port 8095 --reload
```

### Frontend (React + TypeScript + Vite)

```bash
cd frontend
npm install
npm run dev
```

---

## 5. Automated Testing, Linting & Verification

```bash
# Backend Tests, Linting & Type Checking
cd backend
.\.venv\Scripts\pytest
.\.venv\Scripts\ruff check app tests
.\.venv\Scripts\mypy app

# Frontend Unit Tests, Linting, Formatting & Production Build
cd ../frontend
npm run test
npm run lint
npm run format:check
npm run build

# End-to-End Browser Workflow Verification
npx playwright test
```

---

## 6. Documentation Index

- [ARCHITECTURE.md](./ARCHITECTURE.md) — Monorepo system architecture, data flow, and component design
- [DATABASE.md](./DATABASE.md) — Entity-Relationship schema across all 14 normalized tables & `pgvector` indexing
- [API_DOCUMENTATION.md](./API_DOCUMENTATION.md) — Complete `/api/v1` REST endpoint reference & payloads
- [AI_PIPELINE.md](./AI_PIPELINE.md) — Sentiment engine, topic extraction, 64D embeddings, and 10-step Hybrid RAG Copilot
- [EVALUATION.md](./EVALUATION.md) — LLM & RAG evaluation methodology, benchmark cases, and metrics
- [SECURITY.md](./SECURITY.md) — Input validation, rate limiting, secret management, and AI safety guardrails
