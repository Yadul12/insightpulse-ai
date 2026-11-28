# AI, NLP & Hybrid RAG Pipeline — InsightPulse AI

## 1. Customer Sentiment Engine (`app/services/nlp_engine.py`)

InsightPulse AI classifies consumer feedback into four distinct classes: **Positive**, **Negative**, **Neutral**, and **Mixed**.

### Dual-Provider Architecture
1. **Explainable Baseline Classifier (`heuristic_baseline_v1` / `lexicon-rule-engine-v1`)**
   - Uses domain-curated personal care & beauty polarity lexicons (`POSITIVE_CUES`, `NEGATIVE_CUES`).
   - **Negation-Aware Windowing:** Correctly scores negated complaints (`"no irritation"`, `"no breakouts"`, `"no white cast"`, `"not sticky"`, `"not greasy"`) as positive safety/sensory signals rather than false-positive defects.
   - **Adversative Contrast Detection:** Identifies mixed reviews containing contrast markers (`"but"`, `"however"`, `"although"`) paired with both positive efficacy praise and negative packaging/pricing complaints.
   - **Rating-vs-Sentiment Discrepancy Flagging:** Flags records where a 4–5 star rating co-occurs with negative text polarity (e.g., *"4 stars for the serum glow, but the pump broke on day 3"*).
2. **OpenAI-Compatible LLM Classifier (`openai_compatible_llm`)**
   - Activated when `AI_PROVIDER_MODE=openai` and `OPENAI_API_KEY` is supplied.
   - Calls `/chat/completions` with `response_format={"type": "json_object"}` and temperature `0.0`.
   - **Strict Provenance Rule:** Heuristic classifications are never silently labeled as LLM outputs; every `review_sentiments` record persists the exact `provider` and `model_name`.

---

## 2. Topic Extraction & Issue Detection

Each review is scanned against the administrator-editable `topic_category_definitions` taxonomy:
- **9 Core VoC Topics:** `packaging_quality`, `product_leakage`, `product_fragrance`, `skin_irritation`, `product_effectiveness`, `texture_absorption`, `pricing_value`, `delivery_experience`, `ingredient_preferences`.
- For each detected topic, the engine extracts:
  - `matched_keywords`: Exact aliases and issue triggers found in the review text.
  - `extracted_phrase`: Contextual text window surrounding the primary trigger.
  - `is_issue`: Boolean defect indicator triggered when explicit `issue_keywords` match or negative polarity occurs within the local context window.
  - `relevance_score`: Confidence score (`0.74` – `0.99`) based on keyword density and issue specificity.

---

## 3. 64-Dimensional Semantic + Lexical Embeddings

Every review is embedded into a normalized 64-dimensional vector stored in PostgreSQL `pgvector` (`Vector(64)`):
- **Dimensions 0..17:** Concept activations across the 9 core VoC topics (mention intensity & issue severity).
- **Dimensions 18..29:** Domain vertical & functional axes (skincare, haircare, sun care, bodycare, packaging hardware, leakage, aroma, dermal safety, texture, pricing, logistics, praise).
- **Dimensions 30..63:** Signed MD5 random-projection token hashes ensuring fine-grained lexical recall.

---

## 4. 10-Step Hybrid RAG Customer Intelligence Copilot (`app/services/rag_copilot.py`)

1. **Metadata Filtering & Query Intent Extraction:** Parses explicit filters (`brand`, `product_id`, `category`, `platform`, `sentiment`, `rating`, `date_from`, `date_to`) and automatically resolves product/topic entities mentioned in natural language.
2. **Text Normalization:** Cleans query text and extracts non-stopword domain tokens.
3. **Query Embedding Generation:** Computes the 64D query vector.
4. **PostgreSQL `pgvector` Retrieval:** Orders candidate reviews using `ReviewEmbedding.embedding.cosine_distance(query_vec)` (`<=>` operator).
5. **Lexical & Topic Overlap Scoring:** Computes token overlap and topic tag intersection against candidate reviews.
6. **Hybrid Reranking:** Combines scores via `0.48 * semantic_cosine + 0.34 * lexical_overlap + topic_boost + recency_boost`.
7. **Evidence Sufficiency & Hallucination Guardrail:** Checks whether unrecognized out-of-domain concepts (e.g., *"Bluetooth pairing"*, *"cryptocurrency staking"*) have zero factual hits or whether hybrid similarity falls below the grounding threshold. If insufficient, immediately sets `insufficient_evidence = True` and abstains from fabricating claims.
8. **Prompt Version Injection:** Loads the selected prompt template (`v1.0-grounded-strict`, `v1.1-executive-concise`, or `v1.2-root-cause-analytic`).
9. **Structured Synthesis:** Generates `executive_summary`, `key_findings`, strictly separated `observed_facts` vs. `suggested_actions`, and `confidence_level`.
10. **Traceable Citation Mapping:** Returns the full `supporting_evidence` records and clickable `[REV-XXXXX]` IDs persisted in `chat_sessions` and `chat_messages`.
