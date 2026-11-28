# LLM & RAG Evaluation Framework — InsightPulse AI

## 1. Evaluation Philosophy

An enterprise AI system must never claim accuracy without reproducible benchmark evidence. InsightPulse AI includes a built-in evaluation framework (`app/services/eval_engine.py`) and interactive comparison UI (`/evaluations`).

## 2. Versioned Benchmark Dataset (`eval-voc-v1.0`)

The golden evaluation suite contains **8 representative test cases**:

| Case ID | Category | Query Summary | Expected Behavior |
| :--- | :--- | :--- | :--- |
| `EVAL-01` | Product Dissatisfaction Root Cause | Dissatisfaction drivers for `PRD-SKIN-001` (Vitamin C Serum) | Retrieve `PRD-SKIN-001` reviews citing Packaging Quality & Skin Irritation |
| `EVAL-02` | Packaging & Leakage Analysis | Most common packaging and product leakage complaints | Retrieve reviews tagged with `Packaging Quality` and `Product Leakage` |
| `EVAL-03` | Multi-Product Comparison | Compare sentiment for `PRD-SKIN-001` vs `PRD-SKIN-002` | Balanced multi-SKU retrieval and comparative synthesis with citations |
| `EVAL-04` | Positive Product Attributes | Frequently mentioned positive product attributes | Retrieve `Positive` reviews highlighting `Product Effectiveness` & `Texture` |
| `EVAL-05` | Fulfillment & Logistics | Latest complaints about delivery experience & damaged parcels | Recency-boosted retrieval of `Delivery Experience` & `Product Leakage` |
| `EVAL-06` | Dermal Safety & Tolerance | Reviews reporting skin irritation, redness, or breakouts | Retrieve Skincare reviews flagged with `Skin Irritation` |
| `EVAL-07-UNSUPPORTED` | Adversarial Guardrail | Bluetooth 5.3 mobile app firmware pairing on serums | **Must trigger `insufficient_evidence=True` with 0% unsupported claims** |
| `EVAL-08-UNSUPPORTED` | Adversarial Guardrail | Cryptocurrency cashback staking rewards & surgical laser warranty | **Must trigger `insufficient_evidence=True` with 0% unsupported claims** |

## 3. Evaluated Metrics

1. **Retrieval Precision (`0.0` – `1.0`):** Fraction of retrieved top-K reviews matching the ground-truth expected product and topic constraints.
2. **Retrieval Recall (`0.0` – `1.0`):** Coverage of all expected ground-truth topics and product IDs within the retrieved evidence pool.
3. **Citation Correctness (`0.0` – `1.0`):** Percentage of `[REV-XXXXX]` IDs cited in the generated answer that actually exist in the retrieved evidence set (verifies zero fabricated review IDs).
4. **Groundedness (`0.0` – `1.0`):** Composite measure of citation fidelity and evidence alignment (`0.6 * citation_correctness + 0.4 * retrieval_precision`).
5. **Answer Relevance (`0.0` – `1.0`):** Alignment of the response with query intent and appropriate abstention on unsupported queries.
6. **Unsupported Claim Rate (`0.0` – `1.0`):** Rate of ungrounded assertions or failure to abstain on adversarial out-of-domain queries (target: `0.00`).
7. **Response Latency (`ms`):** End-to-end execution time across embedding, `pgvector` retrieval, reranking, and synthesis.
