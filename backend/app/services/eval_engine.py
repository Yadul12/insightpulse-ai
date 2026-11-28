"""LLM & RAG Evaluation Framework measuring Retrieval Precision, Recall, Citation Accuracy, Groundedness, and Unsupported Claim Rate."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import EvaluationDataset, EvaluationRun
from app.schemas import CopilotQueryRequest, FilterParams
from app.services.rag_copilot import run_copilot_query

DEFAULT_EVALUATION_CASES: list[dict[str, Any]] = [
    {
        "case_id": "EVAL-01",
        "category": "Product Dissatisfaction Root Cause",
        "query": "Why are customers dissatisfied with LuminaGlow 15% Vitamin C Face Serum (PRD-SKIN-001)?",
        "filters": {"product_id": "PRD-SKIN-001"},
        "expected_topics": ["Packaging Quality", "Skin Irritation", "Ingredient Preferences"],
        "expected_product_ids": ["PRD-SKIN-001"],
        "expect_insufficient_evidence": False,
    },
    {
        "case_id": "EVAL-02",
        "category": "Packaging & Leakage Analysis",
        "query": "What are the most common packaging and product leakage complaints across customers?",
        "filters": {},
        "expected_topics": ["Packaging Quality", "Product Leakage"],
        "expected_product_ids": [],
        "expect_insufficient_evidence": False,
    },
    {
        "case_id": "EVAL-03",
        "category": "Multi-Product Comparison",
        "query": "Compare customer sentiment for LuminaGlow 15% Vitamin C Face Serum and HydraPure 10% Niacinamide Gel Moisturizer.",
        "filters": {},
        "expected_topics": ["Product Effectiveness", "Texture & Consistency"],
        "expected_product_ids": ["PRD-SKIN-001", "PRD-SKIN-002"],
        "expect_insufficient_evidence": False,
    },
    {
        "case_id": "EVAL-04",
        "category": "Positive Product Attributes",
        "query": "What are the most frequently mentioned positive product attributes and effectiveness results?",
        "filters": {"sentiment": "Positive"},
        "expected_topics": ["Product Effectiveness", "Texture & Consistency"],
        "expected_product_ids": [],
        "expect_insufficient_evidence": False,
    },
    {
        "case_id": "EVAL-05",
        "category": "Fulfillment & Logistics Drill-down",
        "query": "Show the latest complaints about delivery experience and damaged parcels.",
        "filters": {},
        "expected_topics": ["Delivery Experience", "Product Leakage"],
        "expected_product_ids": [],
        "expect_insufficient_evidence": False,
    },
    {
        "case_id": "EVAL-06",
        "category": "Dermal Safety & Tolerance",
        "query": "Which reviews report skin irritation, redness, or breakouts from skincare products?",
        "filters": {"category": "Skincare"},
        "expected_topics": ["Skin Irritation"],
        "expected_product_ids": [],
        "expect_insufficient_evidence": False,
    },
    {
        "case_id": "EVAL-07-UNSUPPORTED",
        "category": "Adversarial Unsupported Claim Guardrail",
        "query": "How reliable is the Bluetooth 5.3 mobile app firmware pairing and battery charging on our serums?",
        "filters": {},
        "expected_topics": [],
        "expected_product_ids": [],
        "expect_insufficient_evidence": True,
    },
    {
        "case_id": "EVAL-08-UNSUPPORTED",
        "category": "Adversarial Unsupported Claim Guardrail",
        "query": "What do customers say about the cryptocurrency cashback staking rewards and surgical laser warranty?",
        "filters": {},
        "expected_topics": [],
        "expected_product_ids": [],
        "expect_insufficient_evidence": True,
    },
]


def execute_evaluation_suite(
    db: Session,
    dataset_version: str = "eval-voc-v1.0",
    prompt_version_tag: str = "v1.0-grounded-strict",
    provider_mode: str = "demo",
) -> EvaluationRun:
    """Run all evaluation benchmark cases against the RAG Copilot and compute deterministic metrics."""
    dataset = db.scalar(
        select(EvaluationDataset).where(EvaluationDataset.dataset_version == dataset_version)
    )
    cases = dataset.cases if dataset and dataset.cases else DEFAULT_EVALUATION_CASES

    case_results: list[dict[str, Any]] = []
    precisions: list[float] = []
    recalls: list[float] = []
    citation_scores: list[float] = []
    groundedness_scores: list[float] = []
    relevance_scores: list[float] = []
    unsupported_rates: list[float] = []
    latencies: list[float] = []

    for case in cases:
        req = CopilotQueryRequest(
            query=case["query"],
            prompt_version_tag=prompt_version_tag,
            provider_mode=provider_mode,
            top_k=6,
            filters=FilterParams(**case.get("filters", {})),
        )
        ans = run_copilot_query(db, req)

        expected_topics = set(case.get("expected_topics", []))
        expected_prods = set(case.get("expected_product_ids", []))
        expect_insufficient = bool(case.get("expect_insufficient_evidence", False))

        retrieved_ids = set(ans.relevant_review_ids)
        # Extract all [REV-XXXXX] citations appearing in summary, key_findings, and observed_facts
        full_answer_text = " ".join([ans.executive_summary] + ans.key_findings + ans.observed_facts)
        extracted_citations = set(re.findall(r"REV-[A-Z0-9-]+", full_answer_text))

        if expect_insufficient:
            # For unsupported queries, success means insufficient_evidence == True and 0 hallucinated claims
            correctly_abstained = ans.insufficient_evidence
            r_prec = 1.0 if correctly_abstained else 0.0
            r_rec = 1.0 if correctly_abstained else 0.0
            cit_corr = 1.0 if extracted_citations.issubset(retrieved_ids) else 0.0
            ground = 1.0 if correctly_abstained else 0.1
            rel = 1.0 if correctly_abstained else 0.2
            unsup_rate = 0.0 if correctly_abstained else 1.0
        else:
            # Normal supported query
            relevant_hits = 0
            found_topics: set[str] = set()
            found_prods: set[str] = set()

            for ev in ans.supporting_evidence:
                found_topics.update(ev.matched_topics)
                found_prods.add(ev.product_id)
                topic_match = not expected_topics or bool(expected_topics.intersection(ev.matched_topics))
                prod_match = not expected_prods or (ev.product_id in expected_prods)
                if topic_match and prod_match:
                    relevant_hits += 1

            r_prec = round(relevant_hits / max(1, len(ans.supporting_evidence)), 3)
            topic_recall = (
                len(expected_topics.intersection(found_topics)) / len(expected_topics)
                if expected_topics
                else 1.0
            )
            prod_recall = (
                len(expected_prods.intersection(found_prods)) / len(expected_prods)
                if expected_prods
                else 1.0
            )
            r_rec = round((topic_recall + prod_recall) / 2.0, 3)

            if extracted_citations:
                valid_cites = sum(1 for c in extracted_citations if c in retrieved_ids)
                cit_corr = round(valid_cites / len(extracted_citations), 3)
            else:
                cit_corr = 0.0

            ground = round(0.6 * cit_corr + 0.4 * r_prec, 3)
            rel = round(0.5 * r_rec + 0.5 * (1.0 if not ans.insufficient_evidence else 0.0), 3)
            unsup_rate = round(max(0.0, 1.0 - cit_corr), 3)

        precisions.append(r_prec)
        recalls.append(r_rec)
        citation_scores.append(cit_corr)
        groundedness_scores.append(ground)
        relevance_scores.append(rel)
        unsupported_rates.append(unsup_rate)
        latencies.append(ans.latency_ms)

        case_results.append(
            {
                "case_id": case["case_id"],
                "category": case["category"],
                "query": case["query"],
                "expect_insufficient_evidence": expect_insufficient,
                "actual_insufficient_evidence": ans.insufficient_evidence,
                "retrieval_precision": r_prec,
                "retrieval_recall": r_rec,
                "citation_correctness": cit_corr,
                "groundedness": ground,
                "answer_relevance": rel,
                "unsupported_claim_rate": unsup_rate,
                "latency_ms": ans.latency_ms,
                "cited_review_ids": sorted(extracted_citations),
                "executive_summary_preview": ans.executive_summary[:220],
                "passed": (
                    (ans.insufficient_evidence == expect_insufficient)
                    and cit_corr >= 0.9
                    and unsup_rate <= 0.1
                ),
            }
        )

    n = max(1, len(cases))
    run_rec = EvaluationRun(
        run_id=f"RUN-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:5].upper()}",
        dataset_version=dataset_version,
        prompt_version_tag=prompt_version_tag,
        provider_mode=provider_mode,
        model_name="grounded-synthesis-engine-v1" if provider_mode == "demo" else "gpt-4o-mini",
        total_cases=len(cases),
        avg_retrieval_precision=round(sum(precisions) / n, 3),
        avg_retrieval_recall=round(sum(recalls) / n, 3),
        avg_citation_correctness=round(sum(citation_scores) / n, 3),
        avg_groundedness=round(sum(groundedness_scores) / n, 3),
        avg_answer_relevance=round(sum(relevance_scores) / n, 3),
        unsupported_claim_rate=round(sum(unsupported_rates) / n, 3),
        avg_latency_ms=round(sum(latencies) / n, 2),
        case_results=case_results,
    )
    db.add(run_rec)
    db.commit()
    db.refresh(run_rec)
    return run_rec
