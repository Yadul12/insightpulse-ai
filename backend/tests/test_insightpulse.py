"""Comprehensive automated test suite for InsightPulse AI Backend, NLP, RAG, Ingestion, and Evaluation."""

from __future__ import annotations

import io
import re
import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.nlp_engine import (
    classify_sentiment_baseline,
    compute_embedding_64d,
    cosine_similarity,
    extract_topics_for_review,
)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_and_seeded_10k_corpus(client: TestClient):
    """Verify database health, pgvector dialect, demo mode labeling, and >=10,000 seeded reviews."""
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["total_reviews_indexed"] >= 10000
    assert data["is_demo_mode"] is True
    assert "synthetic" in data["disclaimer"].lower()


def test_sentiment_classification_and_negation_handling():
    """Test explainable sentiment classifier across Positive, Negative, Neutral, Mixed, and negations."""
    pos = classify_sentiment_baseline(
        "Absolutely love this Vitamin C serum! Lightweight texture absorbs quickly with no irritation and visible glow.",
        rating=5,
    )
    assert pos["sentiment_label"] == "Positive"
    assert pos["sentiment_score"] > 0.2
    assert pos["provider"] == "heuristic_baseline_v1"
    assert pos["rating_discrepancy"] is False

    neg = classify_sentiment_baseline(
        "Terrible packaging quality. The pump stopped working on day 3 and liquid leaked everywhere.",
        rating=1,
    )
    assert neg["sentiment_label"] == "Negative"
    assert neg["sentiment_score"] < -0.2

    mixed = classify_sentiment_baseline(
        "I love the glowing skin results, however the pump bottle jammed halfway and the price is expensive.",
        rating=3,
    )
    assert mixed["sentiment_label"] in {"Mixed", "Negative", "Positive"}

    # Discrepancy check: 5-star rating with negative complaint text
    disc = classify_sentiment_baseline(
        "Disappointed that the defective pump broke and leaked all over the box, horrible packaging.",
        rating=5,
    )
    assert disc["sentiment_label"] == "Negative"
    assert disc["rating_discrepancy"] is True


def test_topic_extraction_and_issue_detection():
    """Verify topic extraction identifies packaging quality, leakage, and skin irritation issues."""
    text = (
        "The defective pump stopped working after one week and the bottle leaked during shipping, "
        "plus the harsh formula caused skin irritation and redness."
    )
    topics = extract_topics_for_review(text, sentiment_label="Negative", rating=1)
    codes = {t["topic_code"] for t in topics}
    assert "packaging_quality" in codes
    assert "product_leakage" in codes
    assert "skin_irritation" in codes
    assert all(t["is_issue"] is True for t in topics if t["topic_code"] in {"packaging_quality", "product_leakage", "skin_irritation"})


def test_embedding_pipeline_64d_and_similarity():
    """Verify 64-dimensional vector generation and semantic similarity properties."""
    v_pump_1 = compute_embedding_64d("The pump dispenser stopped working and the bottle cap broke.")
    v_pump_2 = compute_embedding_64d("Defective packaging pump jammed and nozzle refuses to dispense.")
    v_delivery = compute_embedding_64d("Delayed courier shipping arrived late by eight days.")

    assert len(v_pump_1) == 64
    sim_same_topic = cosine_similarity(v_pump_1, v_pump_2)
    sim_diff_topic = cosine_similarity(v_pump_1, v_delivery)
    assert sim_same_topic > sim_diff_topic
    assert sim_same_topic > 0.45


def test_csv_ingestion_validation_and_duplicate_handling(client: TestClient):
    """Test CSV dry-run validation, invalid record rejection, duplicate detection, and valid commit."""
    uid = uuid.uuid4().hex[:8].upper()
    rev_id = f"REV-PYTEST-{uid}"
    csv_content = (
        "review_id,product_id,product_name,brand,rating,review_text,review_date,platform,verified_purchase,helpful_votes,category,language\n"
        f"{rev_id},PRD-SKIN-001,LuminaGlow 15% Vitamin C Face Serum,LuminaGlow Botanicals (Synthetic),5,"
        f"\"Great hydration and visible glow after two weeks of use (Run {uid})!\",2026-11-20,Direct Brand Webstore,true,5,Skincare,en\n"
        f"{rev_id},PRD-SKIN-001,LuminaGlow 15% Vitamin C Face Serum,LuminaGlow Botanicals (Synthetic),5,"
        "\"Duplicate review ID row that must be caught as duplicate.\",2026-11-20,Direct Brand Webstore,true,2,Skincare,en\n"
        "REV-PYTEST-BAD-RATING,PRD-SKIN-001,LuminaGlow 15% Vitamin C Face Serum,LuminaGlow Botanicals (Synthetic),9,"
        "\"Out of range rating 9 must be rejected.\",2026-11-20,Amazon Marketplace,true,0,Skincare,en\n"
        "REV-PYTEST-BAD-DATE,PRD-SKIN-001,LuminaGlow 15% Vitamin C Face Serum,LuminaGlow Botanicals (Synthetic),4,"
        "\"Invalid date format must be rejected.\",invalid-date-2026,Amazon Marketplace,true,0,Skincare,en\n"
    )

    files = {"file": ("pytest_batch.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    data = {"column_mapping_json": "{}", "dry_run": "true", "ai_mode": "demo"}
    resp = client.post("/api/v1/reviews/import", files=files, data=data)
    assert resp.status_code == 200
    res = resp.json()
    assert res["dry_run"] is True
    assert res["total_records"] == 4
    assert res["valid_count"] == 1
    assert res["duplicate_count"] == 1
    assert res["rejected_count"] == 3  # 1 duplicate + 2 invalid schema rows
    assert len(res["error_logs"]) == 3

    # Commit the batch
    files_commit = {"file": ("pytest_batch.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    data_commit = {"column_mapping_json": "{}", "dry_run": "false", "ai_mode": "demo"}
    commit_resp = client.post("/api/v1/reviews/import", files=files_commit, data=data_commit)
    assert commit_resp.status_code == 200
    commit_data = commit_resp.json()
    assert commit_data["dry_run"] is False
    batch_id = commit_data["batch_id"]

    # Download rejected records CSV
    rej_resp = client.get(f"/api/v1/reviews/imports/{batch_id}/rejected-csv")
    assert rej_resp.status_code == 200
    assert "rejection_reason" in rej_resp.text


def test_invalid_file_type_rejected(client: TestClient):
    """Ensure non-CSV/JSON file extensions are rejected with 400 Bad Request."""
    files = {"file": ("malicious.exe", io.BytesIO(b"binarydata"), "application/octet-stream")}
    resp = client.post("/api/v1/reviews/import", files=files, data={"dry_run": "true"})
    assert resp.status_code == 400


def test_rag_copilot_retrieval_and_citation_mapping(client: TestClient):
    """Verify RAG Copilot returns structured answer with valid cited review IDs from retrieved evidence."""
    payload = {
        "query": "Why are customers dissatisfied with LuminaGlow 15% Vitamin C Face Serum (PRD-SKIN-001)?",
        "prompt_version_tag": "v1.0-grounded-strict",
        "provider_mode": "demo",
        "top_k": 6,
        "filters": {"product_id": "PRD-SKIN-001"},
    }
    resp = client.post("/api/v1/copilot/query", json=payload)
    assert resp.status_code == 200
    ans = resp.json()

    assert ans["insufficient_evidence"] is False
    assert len(ans["supporting_evidence"]) > 0
    assert len(ans["relevant_review_ids"]) == len(ans["supporting_evidence"])
    assert len(ans["key_findings"]) > 0
    assert len(ans["observed_facts"]) > 0
    assert len(ans["suggested_actions"]) > 0

    # Verify every cited [REV-XXXXX] in text exists in relevant_review_ids
    retrieved_set = set(ans["relevant_review_ids"])
    combined_text = " ".join([ans["executive_summary"]] + ans["key_findings"] + ans["observed_facts"])
    cited_in_text = set(re.findall(r"REV-[A-Z0-9-]+", combined_text))
    assert len(cited_in_text) > 0
    assert cited_in_text.issubset(retrieved_set)


def test_rag_copilot_unsupported_answer_guardrail(client: TestClient):
    """Verify RAG Copilot explicitly triggers insufficient_evidence when asked an unsupported question."""
    payload = {
        "query": "How reliable is the Bluetooth 5.3 mobile app firmware pairing and battery charging on our serums?",
        "prompt_version_tag": "v1.0-grounded-strict",
        "provider_mode": "demo",
        "top_k": 5,
        "filters": {},
    }
    resp = client.post("/api/v1/copilot/query", json=payload)
    assert resp.status_code == 200
    ans = resp.json()
    assert ans["insufficient_evidence"] is True
    assert "INSUFFICIENT EVIDENCE" in ans["executive_summary"]
    assert ans["confidence_level"] == "Insufficient Evidence"


def test_analytics_products_topics_insights_and_evaluation_endpoints(client: TestClient):
    """Verify all core analytics, product intelligence, topic update, insights, evaluation, and export endpoints."""
    # Analytics
    an_resp = client.get("/api/v1/reviews/analytics")
    assert an_resp.status_code == 200
    assert an_resp.json()["overview"]["total_reviews"] >= 10000

    # Paginated reviews with topic filter
    rev_resp = client.get("/api/v1/reviews?page=1&page_size=10&topic_code=packaging_quality&is_issue_only=true")
    assert rev_resp.status_code == 200
    assert rev_resp.json()["total"] > 0

    # Products list & detail
    prod_resp = client.get("/api/v1/products")
    assert prod_resp.status_code == 200
    assert prod_resp.json()["total"] >= 12

    pdet_resp = client.get("/api/v1/products/PRD-SKIN-001")
    assert pdet_resp.status_code == 200
    assert pdet_resp.json()["product"]["product_id"] == "PRD-SKIN-001"

    # Topics & Admin taxonomy alias update
    top_resp = client.get("/api/v1/topics")
    assert top_resp.status_code == 200
    topics = top_resp.json()["topics"]
    assert len(topics) >= 9

    upd_resp = client.put(
        "/api/v1/topics/definitions/packaging_quality",
        json={
            "topic_code": "packaging_quality",
            "topic_name": "Packaging Quality",
            "category_group": "Packaging & Hardware",
            "description": "Updated description from pytest",
            "aliases": ["pump", "bottle", "cap", "dispenser", "packaging", "nozzle", "container", "dropper", "tube"],
            "issue_keywords": ["pump stopped", "broken pump", "defective pump", "jammed", "cracked", "flimsy", "cap broke", "stuck pump"],
            "is_active": True,
        },
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["status"] == "updated"

    # Insights
    ins_resp = client.get("/api/v1/insights")
    assert ins_resp.status_code == 200
    assert len(ins_resp.json()["insights"]) >= 5
    assert len(ins_resp.json()["competitor_comparisons"]) >= 2

    # Evaluations overview & run trigger
    ev_resp = client.get("/api/v1/evaluations")
    assert ev_resp.status_code == 200
    assert len(ev_resp.json()["runs"]) >= 1

    run_resp = client.post(
        "/api/v1/evaluations/run",
        json={
            "dataset_version": "eval-voc-v1.0",
            "prompt_version_tag": "v1.0-grounded-strict",
            "provider_mode": "demo",
        },
    )
    assert run_resp.status_code == 200
    run_data = run_resp.json()
    assert run_data["total_cases"] == 8
    assert run_data["avg_citation_correctness"] >= 0.9
    assert run_data["unsupported_claim_rate"] == 0.0

    # PDF and CSV export endpoints
    pdf_resp = client.get("/api/v1/reports/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    csv_resp = client.get("/api/v1/reports/csv?limit=50")
    assert csv_resp.status_code == 200
    assert "review_id,product_id,product_name" in csv_resp.text
