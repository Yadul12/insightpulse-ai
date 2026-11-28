"""SQLAlchemy 2.0 ORM models for InsightPulse AI."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class EmbeddingVector(TypeDecorator):
    """Cross-dialect vector type using pgvector Vector(64) on PostgreSQL and JSON on SQLite."""

    impl = JSON
    cache_ok = True

    def __init__(self, dim: int = 64, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.dim = dim

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(Vector(self.dim))
        return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: Any, dialect):
        if value is None:
            return None
        return [float(x) for x in value]

    def process_result_value(self, value: Any, dialect):
        if value is None:
            return None
        return [float(x) for x in value]


class Brand(Base):
    __tablename__ = "brands"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    brand_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    market_segment: Mapped[str] = mapped_column(String(128), nullable=False, default="D2C Personal Care")
    is_portfolio_brand: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    products: Mapped[list[Product]] = relationship("Product", back_populates="brand_rel")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False, index=True)
    brand_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    sub_category: Mapped[str] = mapped_column(String(128), nullable=False, default="General")
    mrp_price: Mapped[float] = mapped_column(Float, nullable=False, default=399.0)
    packaging_type: Mapped[str] = mapped_column(String(128), nullable=False, default="Pump Bottle")
    key_ingredients: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    launch_date: Mapped[date] = mapped_column(Date, nullable=False, default=date(2025, 1, 15))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand_rel: Mapped[Brand] = relationship("Brand", back_populates="products")
    reviews: Mapped[list[Review]] = relationship("Review", back_populates="product_rel")


class ReviewImport(Base):
    __tablename__ = "review_imports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False, default="csv")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed", index=True)
    total_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    valid_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duplicate_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rejected_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    column_mapping: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    error_logs: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    rejected_csv_content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    reviews: Mapped[list[Review]] = relationship("Review", back_populates="import_batch")


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        Index("ix_reviews_product_date", "product_id", "review_date"),
        Index("ix_reviews_brand_category", "brand", "category"),
        Index("ix_reviews_platform_rating", "platform", "rating"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    import_id: Mapped[int | None] = mapped_column(
        ForeignKey("review_imports.id", ondelete="SET NULL"), nullable=True, index=True
    )
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.product_id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    brand: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    rating: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    review_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    review_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    verified_purchase: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    helpful_votes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    category: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    language: Mapped[str] = mapped_column(String(32), nullable=False, default="en")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    product_rel: Mapped[Product] = relationship("Product", back_populates="reviews")
    import_batch: Mapped[ReviewImport | None] = relationship("ReviewImport", back_populates="reviews")
    sentiment: Mapped[ReviewSentiment | None] = relationship(
        "ReviewSentiment", back_populates="review", uselist=False, cascade="all, delete-orphan"
    )
    topics: Mapped[list[ReviewTopic]] = relationship(
        "ReviewTopic", back_populates="review", cascade="all, delete-orphan"
    )
    embedding: Mapped[ReviewEmbedding | None] = relationship(
        "ReviewEmbedding", back_populates="review", uselist=False, cascade="all, delete-orphan"
    )


class ReviewSentiment(Base):
    __tablename__ = "review_sentiments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(
        ForeignKey("reviews.review_id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    sentiment_label: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    sentiment_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False, default="heuristic_baseline_v1")
    model_name: Mapped[str] = mapped_column(String(128), nullable=False, default="lexicon-rule-engine-v1")
    rating_discrepancy: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False, default="")
    analyzed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    review: Mapped[Review] = relationship("Review", back_populates="sentiment")


class TopicCategoryDefinition(Base):
    """Administrator-editable topic categories and aliases."""

    __tablename__ = "topic_category_definitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    topic_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    topic_name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    category_group: Mapped[str] = mapped_column(String(128), nullable=False, default="Product Quality")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    aliases: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    issue_keywords: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ReviewTopic(Base):
    __tablename__ = "review_topics"
    __table_args__ = (
        UniqueConstraint("review_id", "topic_code", name="uq_review_topic_code"),
        Index("ix_review_topics_code_issue", "topic_code", "is_issue"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(
        ForeignKey("reviews.review_id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    topic_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    category_group: Mapped[str] = mapped_column(String(128), nullable=False, default="Product Quality")
    is_issue: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    matched_keywords: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    extracted_phrase: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    relevance_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.85)
    topic_sentiment: Mapped[str] = mapped_column(String(32), nullable=False, default="Neutral")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    review: Mapped[Review] = relationship("Review", back_populates="topics")


class ReviewEmbedding(Base):
    __tablename__ = "review_embeddings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(
        ForeignKey("reviews.review_id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False, default="deterministic_semantic_v1")
    model_name: Mapped[str] = mapped_column(String(128), nullable=False, default="voc-embed-64d-v1")
    dimension: Mapped[int] = mapped_column(Integer, nullable=False, default=64)
    embedding: Mapped[list[float]] = mapped_column(EmbeddingVector(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    review: Mapped[Review] = relationship("Review", back_populates="embedding")


class ConsumerInsight(Base):
    __tablename__ = "consumer_insights"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    insight_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    business_issue: Mapped[str] = mapped_column(Text, nullable=False)
    insight_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default="high", index=True)
    evidence_summary: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_review_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    impact_assessment: Mapped[str] = mapped_column(Text, nullable=False)
    affected_products: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    affected_category: Mapped[str] = mapped_column(String(128), nullable=False, default="All")
    topic_code: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    trend_delta_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    suggested_action: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_review_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    is_synthetic_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PromptVersion(Base):
    __tablename__ = "prompt_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version_tag: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    task_type: Mapped[str] = mapped_column(String(64), nullable=False, default="rag_copilot")
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    user_template: Mapped[str] = mapped_column(Text, nullable=False)
    temperature: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    active_filters: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    prompt_version_tag: Mapped[str] = mapped_column(String(64), nullable=False, default="v1.0-grounded-strict")
    provider_mode: Mapped[str] = mapped_column(String(64), nullable=False, default="demo")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    messages: Mapped[list[ChatMessage]] = relationship(
        "ChatMessage", back_populates="session", cascade="all, delete-orphan"
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("chat_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    structured_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    cited_review_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    provider_used: Mapped[str] = mapped_column(String(64), nullable=False, default="demo_grounded_rag")
    prompt_version_tag: Mapped[str] = mapped_column(String(64), nullable=False, default="v1.0-grounded-strict")
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped[ChatSession] = relationship("ChatSession", back_populates="messages")


class EvaluationDataset(Base):
    __tablename__ = "evaluation_datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_version: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    cases: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    runs: Mapped[list[EvaluationRun]] = relationship("EvaluationRun", back_populates="dataset")


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    dataset_version: Mapped[str] = mapped_column(
        ForeignKey("evaluation_datasets.dataset_version", ondelete="CASCADE"), nullable=False, index=True
    )
    prompt_version_tag: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    provider_mode: Mapped[str] = mapped_column(String(64), nullable=False)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    total_cases: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_retrieval_precision: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avg_retrieval_recall: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avg_citation_correctness: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avg_groundedness: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avg_answer_relevance: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    unsupported_claim_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avg_latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    case_results: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    dataset: Mapped[EvaluationDataset] = relationship("EvaluationDataset", back_populates="runs")
