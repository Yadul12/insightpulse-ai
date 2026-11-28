# System Architecture — InsightPulse AI

## 1. High-Level Architecture Overview

InsightPulse AI is architected as a modular full-stack monorepo separating presentation, API orchestration, domain intelligence engines, and persistent relational + vector storage.

```
+-----------------------------------------------------------------------------------+
|                           REACT + TYPESCRIPT ENTERPRISE UI                        |
|  [Executive Overview] [Product Intel] [Consumer Sentiment] [Topic & Issue Studio] |
|  [RAG Copilot] [Data Ingestion Studio] [Business Insights & Reports] [Eval Lab]   |
|  Global Filter Context + Traceable Evidence Drill-Down Drawer + TanStack Query    |
+-----------------------------------------+-----------------------------------------+
                                          | REST / JSON (/api/v1/*)
                                          v
+-----------------------------------------------------------------------------------+
|                        FASTAPI APPLICATION LAYER (app/main.py)                    |
|   Rate Limiting Middleware • Security Headers • CORS • Pydantic v2 Validation     |
+--------+----------------+---------------+----------------+---------------+--------+
         |                |               |                |               |
         v                v               v                v               v
+----------------+ +--------------+ +------------+ +---------------+ +--------------+
| Ingestion      | | NLP Sentiment| | Hybrid RAG | | Business      | | LLM & RAG    |
| Engine         | | & Topic      | | Copilot    | | Insights      | | Evaluation   |
| (CSV/JSON,     | | Engine       | | (pgvector +| | Engine        | | Framework    |
| Mapping,       | | (Explainable | | Lexical +  | | (CSAT Index,  | | (Precision,  |
| Deduplication, | | Baseline &   | | Reranking +| | Spike Alerts, | | Recall,      |
| Rejection CSV) | | OpenAI LLM)  | | Guardrails)| | PDF/CSV Gen)  | | Groundedness)|
+--------+-------+ +------+-------+ +-----+------+ +-------+-------+ +------+-------+
         |                |               |                |                |
         +----------------+---------------+----------------+----------------+
                                          | SQLAlchemy 2.0 ORM + Alembic
                                          v
+-----------------------------------------------------------------------------------+
|                     POSTGRESQL 16 + PGVECTOR DATABASE                             |
|  brands • products • review_imports • reviews • review_sentiments • review_topics |
|  topic_category_definitions • review_embeddings (Vector 64) • consumer_insights   |
|  prompt_versions • chat_sessions • chat_messages • evaluation_datasets • runs     |
+-----------------------------------------------------------------------------------+
```

## 2. Monorepo Directory Structure

```text
insightpulse-ai/
├── docker-compose.yml              # Multi-container orchestration (pgvector DB, backend, frontend)
├── .env.example                    # Environment configuration template
├── README.md                       # Setup and operational guide
├── ARCHITECTURE.md                 # System design and component interaction specification
├── DATABASE.md                     # Relational & pgvector schema documentation
├── API_DOCUMENTATION.md            # Versioned REST API specification
├── AI_PIPELINE.md                  # NLP, Embeddings, and Hybrid RAG pipeline documentation
├── EVALUATION.md                   # RAG benchmarking and adversarial guardrail evaluation
├── SECURITY.md                     # Security controls, rate limits, and data privacy
├── backend/
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── alembic/                    # Database migrations (0001_initial_schema.py)
│   ├── app/
│   │   ├── config.py               # Pydantic Settings environment configuration
│   │   ├── database.py             # SQLAlchemy 2.0 engine, session management, pgvector init
│   │   ├── models.py               # 14 normalized ORM tables with EmbeddingVector(64)
│   │   ├── schemas.py              # Pydantic v2 request/response contracts
│   │   ├── seed.py                 # Deterministic 10,250-review synthetic corpus generator
│   │   ├── main.py                 # FastAPI endpoints, middleware, and error handlers
│   │   └── services/
│   │       ├── ingestion_engine.py # CSV/JSON validation, column mapping, deduplication
│   │       ├── nlp_engine.py       # Sentiment classifier, topic extractor, 64D embeddings
│   │       ├── rag_copilot.py      # 10-step Hybrid RAG pipeline & citation guardrails
│   │       ├── insights_engine.py  # Actionable business insight card synthesis
│   │       ├── eval_engine.py      # Automated RAG evaluation suite runner
│   │       └── report_generator.py # FPDF2 executive PDF report & CSV generator
│   └── tests/
│       └── test_insightpulse.py    # Pytest unit and integration test suite
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    ├── vite.config.ts
    ├── playwright.config.ts
    ├── src/
    │   ├── types/api.ts            # Zod schemas & TypeScript interfaces
    │   ├── lib/api.ts              # Typed REST API client
    │   ├── context/FilterContext.tsx # Global filter state & Evidence Drill-Down controller
    │   ├── components/
    │   │   ├── Layout.tsx          # Deep navy sidebar, Demo Mode disclosure banner, filter bar
    │   │   └── ReviewDrawer.tsx    # Slide-over traceable review evidence inspector
    │   ├── pages/
    │   │   ├── OverviewPage.tsx
    │   │   ├── ProductIntelligencePage.tsx
    │   │   ├── ConsumerSentimentPage.tsx
    │   │   ├── TopicExplorerPage.tsx
    │   │   ├── AICopilotPage.tsx
    │   │   ├── DataManagementPage.tsx
    │   │   ├── ReportsPage.tsx
    │   │   └── EvaluationPage.tsx
    │   └── test/
    │       └── App.test.tsx        # Vitest component test suite
    └── e2e/
        └── insightpulse.spec.ts    # Playwright end-to-end browser verification
```

## 3. Key Architectural Decisions

1. **Traceability-First Analytics:** Every aggregated metric, topic count, business insight card, and AI Copilot claim links directly to the underlying `REV-XXXXX` records via the global `ReviewDrawer` evidence inspector.
2. **Cross-Dialect `EmbeddingVector(64)` TypeDecorator:** Uses native `pgvector.sqlalchemy.Vector(64)` and `<=>` cosine distance ordering on PostgreSQL while maintaining seamless JSON vector compatibility for lightweight testing environments.
3. **Explicit Provider Provenance:** Demo mode never pretends to be a live third-party LLM. Every sentiment classification, embedding, and RAG synthesis explicitly records `provider`, `model_name`, and `is_demo_mode`.
