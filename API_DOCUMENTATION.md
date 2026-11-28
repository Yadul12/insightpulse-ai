# REST API Documentation — InsightPulse AI (`/api/v1`)

Interactive OpenAPI / Swagger documentation is automatically served at `http://localhost:8095/docs` and ReDoc at `http://localhost:8095/redoc`.

## 1. System & Metadata Endpoints

### `GET /api/v1/health`
Returns database connectivity, `pgvector` status, indexed review count, active AI provider mode (`demo` vs `openai`), and synthetic dataset seed disclosure.

### `GET /api/v1/filters/metadata`
Returns distinct brands, products, categories, platforms, topics, and date range bounds for global filter controls.

---

## 2. Review Ingestion & Dataset Management

### `POST /api/v1/reviews/import`
Multipart form upload endpoint accepting `.csv` or `.json` files.
- **Form Fields:**
  - `file`: Uploaded `.csv` or `.json` file (max 50 MB)
  - `column_mapping_json`: JSON dictionary mapping target schema fields to uploaded column names
  - `dry_run`: `true` (preview validation without DB commit) or `false` (commit valid records and run NLP + embedding pipeline)
  - `ai_mode`: `"demo"` or `"openai"`
- **Response:** `batch_id`, `total_records`, `valid_count`, `duplicate_count`, `rejected_count`, `preview_valid`, `error_logs`.

### `GET /api/v1/reviews/imports`
Returns historical import batches and validation summaries.

### `GET /api/v1/reviews/imports/{batch_id}/rejected-csv`
Streams a downloadable CSV containing all rejected/duplicate records from the specified batch with a `rejection_reason` column.

---

## 3. Reviews, Sentiment & Topic Analytics

### `GET /api/v1/reviews`
Paginated review listing supporting all global filters (`date_from`, `date_to`, `brand`, `product_id`, `category`, `platform`, `sentiment`, `rating`, `topic_code`, `is_issue_only`, `search`, and comma-separated `review_ids` for evidence drill-down).

### `GET /api/v1/reviews/analytics`
Returns executive KPI overview, sentiment distribution, star rating distribution, monthly sentiment trends, sentiment by product/category/platform, rating-vs-sentiment alignment matrix, and rating-sentiment discrepancy samples.

### `GET /api/v1/products` & `GET /api/v1/products/{product_id}`
Returns product catalog intelligence, rating trajectories, top product-level complaints, and SKU deep-dive profiles.

### `GET /api/v1/topics` & `PUT /api/v1/topics/definitions/{topic_code}`
Returns topic mention counts, issue rates, extracted keyword frequencies, monthly topic trends, and allows administrators to update topic categories, aliases, and issue keywords.

---

## 4. Hybrid RAG Copilot, Business Insights & LLM Evaluation

### `POST /api/v1/copilot/query`
Executes the 10-step Hybrid RAG pipeline.
- **Request Body:**
  ```json
  {
    "query": "Why are customers dissatisfied with LuminaGlow 15% Vitamin C Face Serum (PRD-SKIN-001)?",
    "prompt_version_tag": "v1.0-grounded-strict",
    "provider_mode": "demo",
    "top_k": 8,
    "filters": { "product_id": "PRD-SKIN-001" }
  }
  ```
- **Response (`CopilotStructuredAnswer`):** Includes `executive_summary`, `key_findings`, `observed_facts`, `suggested_actions`, `supporting_evidence`, `relevant_review_ids`, `applied_filters`, `confidence_level`, `evidence_strength_score`, `insufficient_evidence`, `provider_used`, `latency_ms`, and `retrieval_diagnostics`.

### `GET /api/v1/insights`
Returns structured business insight cards, product satisfaction rankings, and portfolio-vs-competitor benchmarks.

### `GET /api/v1/evaluations` & `POST /api/v1/evaluations/run`
Lists evaluation datasets, prompt versions, historical benchmark runs, and triggers new 8-case evaluation benchmark runs.

### `GET /api/v1/reports/pdf` & `GET /api/v1/reports/csv`
Generates and downloads the Executive Voice of Consumer PDF report and filtered CSV review exports.
