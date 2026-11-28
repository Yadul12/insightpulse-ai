# Database Design & Schema — InsightPulse AI

InsightPulse AI uses **PostgreSQL 16** with the **`pgvector`** extension managed via **SQLAlchemy 2.0** and **Alembic** migrations (`backend/alembic/versions/0001_initial_schema.py`).

## 1. Normalized Tables Summary

| Table Name | Primary Key | Unique Constraints & Key Indexes | Purpose |
| :--- | :--- | :--- | :--- |
| `brands` | `id` | `brand_code` (UQ), `name` (UQ) | Stores portfolio brands and synthetic competitor benchmark brands (`is_portfolio_brand`). |
| `products` | `id` | `product_id` (UQ, IX), `brand_id` (FK) | Product catalog metadata including category, MRP price, packaging type, and active ingredients. |
| `review_imports` | `id` | `batch_id` (UQ, IX), `status` (IX) | Audit log of CSV/JSON uploads and seed batches with valid, duplicate, and rejected row counts, error logs, and downloadable rejected CSV content. |
| `reviews` | `id` | `review_id` (UQ, IX), `content_hash` (IX), `(product_id, review_date)` (IX), `(brand, category)` (IX) | Core normalized customer review records linked to `products.product_id` and `review_imports.id`. |
| `review_sentiments` | `id` | `review_id` (UQ, FK -> `reviews.review_id`), `sentiment_label` (IX), `rating_discrepancy` (IX) | Sentiment classification (`Positive`, `Negative`, `Neutral`, `Mixed`), score (`-1.0` to `1.0`), confidence, explicit `provider` / `model_name`, and rating-vs-sentiment discrepancy flag. |
| `topic_category_definitions` | `id` | `topic_code` (UQ, IX), `topic_name` (UQ) | Administrator-editable topic taxonomy storing category groups, aliases, and issue keywords. |
| `review_topics` | `id` | `(review_id, topic_code)` (UQ), `(topic_code, is_issue)` (IX) | Many-to-many extracted topic mentions per review with `is_issue` flag, matched keywords, extracted phrase snippet, and relevance score. |
| `review_embeddings` | `id` | `review_id` (UQ, FK -> `reviews.review_id`) | Stores 64-dimensional normalized vector embeddings (`Vector(64)` via `pgvector`) along with `provider` and `model_name`. |
| `consumer_insights` | `id` | `insight_code` (UQ, IX), `insight_type` (IX), `severity` (IX) | Structured business insight cards with supporting review count, 30-day trend delta, affected SKUs, suggested action, and supporting `review_ids`. |
| `prompt_versions` | `id` | `version_tag` (UQ, IX) | Versioned system prompts and user templates (`v1.0-grounded-strict`, `v1.1-executive-concise`, `v1.2-root-cause-analytic`). |
| `chat_sessions` | `id` | `session_id` (UQ, IX) | Persists RAG Copilot conversation sessions, active metadata filters, and prompt version metadata. |
| `chat_messages` | `id` | `id` (PK), `session_id` (FK, IX) | Stores user queries and structured assistant responses, cited review IDs, provider attribution, and latency. |
| `evaluation_datasets` | `id` | `dataset_version` (UQ, IX) | Versioned golden evaluation benchmark datasets (`eval-voc-v1.0`). |
| `evaluation_runs` | `id` | `run_id` (UQ, IX), `dataset_version` (FK), `prompt_version_tag` (IX) | Stores aggregated and case-level evaluation metrics (Precision, Recall, Citation Correctness, Groundedness, Relevance, Unsupported Claim Rate, Latency). |

## 2. Query Optimization & N+1 Prevention

- All review listing, analytics, and RAG candidate queries use SQLAlchemy `joinedload(Review.sentiment)`, `joinedload(Review.topics)`, and `joinedload(Review.embedding)` to eliminate N+1 query overhead.
- Composite indexes on `(product_id, review_date)`, `(brand, category)`, `(platform, rating)`, and `(topic_code, is_issue)` accelerate multi-filter dashboard queries across 10,250+ records.
- Bulk ingestion during seeding uses batched `sqlalchemy.insert()` statements in chunks of 2,000 rows inside managed transactions.
