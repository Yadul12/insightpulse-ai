"""Pydantic v2 request and response schemas for InsightPulse AI API."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class FilterParams(BaseModel):
    date_from: date | None = None
    date_to: date | None = None
    brand: str | None = None
    product_id: str | None = None
    category: str | None = None
    platform: str | None = None
    sentiment: str | None = None
    rating_min: int | None = Field(default=None, ge=1, le=5)
    rating_max: int | None = Field(default=None, ge=1, le=5)
    search: str | None = None


class TopicTagOut(BaseModel):
    topic_code: str
    topic_name: str
    category_group: str
    is_issue: bool
    matched_keywords: list[str]
    extracted_phrase: str
    relevance_score: float
    topic_sentiment: str


class ReviewOut(BaseModel):
    review_id: str
    product_id: str
    product_name: str
    brand: str
    rating: int
    review_text: str
    review_date: date
    platform: str
    verified_purchase: bool
    helpful_votes: int
    category: str
    language: str
    is_synthetic: bool
    sentiment_label: str
    sentiment_score: float
    sentiment_confidence: float
    sentiment_provider: str
    sentiment_model: str
    rating_discrepancy: bool
    topics: list[TopicTagOut] = []


class PaginatedReviewsOut(BaseModel):
    items: list[ReviewOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class ColumnMappingRequest(BaseModel):
    column_mapping: dict[str, str] = Field(
        default_factory=dict,
        description="Maps target schema fields to uploaded file column names",
    )
    dry_run: bool = False
    ai_mode: str = "demo"


class TopicDefinitionUpdate(BaseModel):
    topic_code: str = Field(..., min_length=2, max_length=64)
    topic_name: str = Field(..., min_length=2, max_length=128)
    category_group: str = Field(default="Product Quality", max_length=128)
    description: str = Field(default="", max_length=500)
    aliases: list[str] = Field(default_factory=list)
    issue_keywords: list[str] = Field(default_factory=list)
    is_active: bool = True


class CopilotQueryRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=1000)
    session_id: str | None = None
    prompt_version_tag: str = "v1.0-grounded-strict"
    provider_mode: str = "demo"
    top_k: int = Field(default=8, ge=3, le=20)
    filters: FilterParams = Field(default_factory=FilterParams)


class CitedReviewEvidence(BaseModel):
    review_id: str
    product_id: str
    product_name: str
    brand: str
    rating: int
    review_date: str
    platform: str
    sentiment_label: str
    review_text: str
    semantic_score: float
    lexical_score: float
    hybrid_score: float
    matched_topics: list[str]


class CopilotStructuredAnswer(BaseModel):
    session_id: str
    query: str
    executive_summary: str
    key_findings: list[str]
    observed_facts: list[str]
    suggested_actions: list[str]
    supporting_evidence: list[CitedReviewEvidence]
    relevant_review_ids: list[str]
    applied_filters: dict[str, Any]
    confidence_level: str
    evidence_strength_score: float
    insufficient_evidence: bool
    insufficient_evidence_reason: str | None = None
    provider_used: str
    model_name: str
    is_demo_mode: bool
    prompt_version_tag: str
    latency_ms: float
    retrieval_diagnostics: dict[str, Any]


class EvaluationRunRequest(BaseModel):
    dataset_version: str = "eval-voc-v1.0"
    prompt_version_tag: str = "v1.0-grounded-strict"
    provider_mode: str = "demo"
