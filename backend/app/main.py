"""FastAPI application entry point and versioned REST API (/api/v1/...) for InsightPulse AI."""

from __future__ import annotations

import json
import logging
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, timedelta
from typing import Any

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.database import Base, SessionLocal, engine, get_db, init_pgvector_extension
from app.models import (
    Brand,
    ChatSession,
    ConsumerInsight,
    EvaluationDataset,
    EvaluationRun,
    Product,
    PromptVersion,
    Review,
    ReviewImport,
    ReviewSentiment,
    ReviewTopic,
    TopicCategoryDefinition,
)
from app.schemas import (
    CopilotQueryRequest,
    CopilotStructuredAnswer,
    EvaluationRunRequest,
    PaginatedReviewsOut,
    ReviewOut,
    TopicDefinitionUpdate,
    TopicTagOut,
)
from app.seed import seed_database_if_needed
from app.services.eval_engine import execute_evaluation_suite
from app.services.ingestion_engine import ingest_review_batch
from app.services.insights_engine import (
    compute_business_intelligence_summary,
    generate_and_persist_insights,
)
from app.services.rag_copilot import run_copilot_query
from app.services.report_generator import (
    generate_executive_pdf_report,
    generate_reviews_csv_export,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("insightpulse.api")
settings = get_settings()

# Simple in-memory rate-limiting tracker per IP
_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database schema and deterministic synthetic dataset on startup."""
    init_pgvector_extension()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database_if_needed(db)
    yield


app = FastAPI(
    title="InsightPulse AI — Voice of Consumer Intelligence Platform API",
    description=(
        "Enterprise AI Customer Intelligence REST API providing multi-source review ingestion, "
        "explainable & LLM sentiment classification, topic extraction, pgvector hybrid RAG copilot, "
        "evidence-backed business insights, and LLM evaluation benchmarking."
    ),
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    """Apply rate limiting, request timing, and structured security headers."""
    start_ts = time.perf_counter()
    client_ip = request.client.host if request.client else "local"
    now = time.time()

    window = _RATE_BUCKETS[client_ip]
    _RATE_BUCKETS[client_ip] = [t for t in window if now - t < 60.0]
    if len(_RATE_BUCKETS[client_ip]) >= settings.RATE_LIMIT_REQUESTS_PER_MINUTE:
        return JSONResponse(
            status_code=429,
            content={
                "error": "rate_limit_exceeded",
                "message": f"Rate limit of {settings.RATE_LIMIT_REQUESTS_PER_MINUTE} requests/min exceeded.",
            },
        )
    _RATE_BUCKETS[client_ip].append(now)

    try:
        response: Response = await call_next(request)
    except Exception as exc:
        logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "message": "An unexpected server error occurred while processing the request.",
                "detail": str(exc),
            },
        )

    elapsed_ms = round((time.perf_counter() - start_ts) * 1000.0, 2)
    response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


def _apply_common_review_filters(
    stmt,
    date_from: date | None = None,
    date_to: date | None = None,
    brand: str | None = None,
    product_id: str | None = None,
    category: str | None = None,
    platform: str | None = None,
    sentiment: str | None = None,
    rating: int | None = None,
    topic_code: str | None = None,
    is_issue_only: bool = False,
    search: str | None = None,
):
    if date_from:
        stmt = stmt.where(Review.review_date >= date_from)
    if date_to:
        stmt = stmt.where(Review.review_date <= date_to)
    if brand and brand != "All":
        stmt = stmt.where(Review.brand == brand)
    if product_id and product_id != "All":
        stmt = stmt.where(Review.product_id == product_id)
    if category and category != "All":
        stmt = stmt.where(Review.category == category)
    if platform and platform != "All":
        stmt = stmt.where(Review.platform == platform)
    if rating is not None:
        stmt = stmt.where(Review.rating == rating)
    if sentiment and sentiment != "All":
        stmt = stmt.join(Review.sentiment).where(ReviewSentiment.sentiment_label == sentiment)
    if topic_code and topic_code != "All":
        stmt = stmt.join(Review.topics).where(ReviewTopic.topic_code == topic_code)
        if is_issue_only:
            stmt = stmt.where(ReviewTopic.is_issue.is_(True))
    elif is_issue_only:
        stmt = stmt.join(Review.topics).where(ReviewTopic.is_issue.is_(True))
    if search and search.strip():
        q = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Review.review_text.ilike(q),
                Review.review_id.ilike(q),
                Review.product_name.ilike(q),
                Review.brand.ilike(q),
            )
        )
    return stmt


def _serialize_review(rev: Review) -> ReviewOut:
    sent = rev.sentiment
    return ReviewOut(
        review_id=rev.review_id,
        product_id=rev.product_id,
        product_name=rev.product_name,
        brand=rev.brand,
        rating=rev.rating,
        review_text=rev.review_text,
        review_date=rev.review_date,
        platform=rev.platform,
        verified_purchase=rev.verified_purchase,
        helpful_votes=rev.helpful_votes,
        category=rev.category,
        language=rev.language,
        is_synthetic=rev.is_synthetic,
        sentiment_label=sent.sentiment_label if sent else "Neutral",
        sentiment_score=sent.sentiment_score if sent else 0.0,
        sentiment_confidence=sent.confidence if sent else 0.75,
        sentiment_provider=sent.provider if sent else "heuristic_baseline_v1",
        sentiment_model=sent.model_name if sent else "lexicon-rule-engine-v1",
        rating_discrepancy=sent.rating_discrepancy if sent else False,
        topics=[
            TopicTagOut(
                topic_code=t.topic_code,
                topic_name=t.topic_name,
                category_group=t.category_group,
                is_issue=t.is_issue,
                matched_keywords=t.matched_keywords,
                extracted_phrase=t.extracted_phrase,
                relevance_score=t.relevance_score,
                topic_sentiment=t.topic_sentiment,
            )
            for t in rev.topics
        ],
    )


@app.get("/api/v1/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    """System health, database connectivity, pgvector dialect status, and AI mode banner info."""
    total_reviews = db.scalar(select(func.count(Review.id))) or 0
    dialect = db.bind.dialect.name if db.bind is not None else "unknown"
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "database_dialect": dialect,
        "pgvector_enabled": dialect == "postgresql",
        "total_reviews_indexed": total_reviews,
        "ai_provider_mode": "openai" if settings.is_live_llm_configured else "demo",
        "is_demo_mode": not settings.is_live_llm_configured,
        "synthetic_seed": settings.SYNTHETIC_SEED,
        "disclaimer": (
            "Independent conceptual portfolio application. All pre-loaded brands, product SKUs, and customer reviews "
            "are deterministically generated synthetic demonstration data."
        ),
    }


@app.get("/api/v1/filters/metadata")
def get_filter_metadata(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return available filter values for brands, products, categories, platforms, and date bounds."""
    brands = [b.name for b in db.scalars(select(Brand).order_by(Brand.name)).all()]
    products = [
        {
            "product_id": p.product_id,
            "product_name": p.product_name,
            "brand": p.brand_name,
            "category": p.category,
        }
        for p in db.scalars(select(Product).order_by(Product.product_id)).all()
    ]
    categories = sorted({p["category"] for p in products})
    platforms = [
        r
        for r in db.scalars(select(Review.platform).distinct().order_by(Review.platform)).all()
        if r
    ]
    min_date = db.scalar(select(func.min(Review.review_date)))
    max_date = db.scalar(select(func.max(Review.review_date)))
    topics = [
        {"topic_code": t.topic_code, "topic_name": t.topic_name, "category_group": t.category_group}
        for t in db.scalars(select(TopicCategoryDefinition).order_by(TopicCategoryDefinition.topic_name)).all()
    ]
    return {
        "brands": brands,
        "products": products,
        "categories": categories,
        "platforms": platforms,
        "sentiments": ["Positive", "Negative", "Neutral", "Mixed"],
        "ratings": [5, 4, 3, 2, 1],
        "topics": topics,
        "min_date": min_date.isoformat() if min_date else "2026-05-01",
        "max_date": max_date.isoformat() if max_date else "2026-11-28",
    }


@app.get("/api/v1/reviews", response_model=PaginatedReviewsOut)
def list_reviews(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
    date_from: date | None = None,
    date_to: date | None = None,
    brand: str | None = None,
    product_id: str | None = None,
    category: str | None = None,
    platform: str | None = None,
    sentiment: str | None = None,
    rating: int | None = Query(default=None, ge=1, le=5),
    topic_code: str | None = None,
    is_issue_only: bool = False,
    search: str | None = None,
    review_ids: str | None = Query(default=None, description="Comma-separated list of review_ids for evidence drilldown"),
    db: Session = Depends(get_db),
) -> PaginatedReviewsOut:
    """List reviews with comprehensive filtering, search, topic drill-down, and pagination."""
    base_stmt = select(Review).options(joinedload(Review.sentiment), joinedload(Review.topics))

    if review_ids:
        id_list = [x.strip() for x in review_ids.split(",") if x.strip()]
        base_stmt = base_stmt.where(Review.review_id.in_(id_list))
    else:
        base_stmt = _apply_common_review_filters(
            base_stmt,
            date_from=date_from,
            date_to=date_to,
            brand=brand,
            product_id=product_id,
            category=category,
            platform=platform,
            sentiment=sentiment,
            rating=rating,
            topic_code=topic_code,
            is_issue_only=is_issue_only,
            search=search,
        )

    # Count distinct matching review IDs
    count_subq = base_stmt.with_only_columns(Review.id).distinct().subquery()
    total = db.scalar(select(func.count()).select_from(count_subq)) or 0

    offset = (page - 1) * page_size
    paged_ids_stmt = (
        base_stmt.with_only_columns(Review.id, Review.review_date)
        .distinct()
        .order_by(Review.review_date.desc(), Review.id.desc())
        .offset(offset)
        .limit(page_size)
    )
    paged_ids = [row[0] for row in db.execute(paged_ids_stmt).all()]

    if not paged_ids:
        return PaginatedReviewsOut(items=[], total=total, page=page, page_size=page_size, total_pages=0)

    items_rows = list(
        db.scalars(
            select(Review)
            .options(joinedload(Review.sentiment), joinedload(Review.topics))
            .where(Review.id.in_(paged_ids))
            .order_by(Review.review_date.desc(), Review.id.desc())
        )
        .unique()
        .all()
    )
    total_pages = (total + page_size - 1) // page_size
    return PaginatedReviewsOut(
        items=[_serialize_review(r) for r in items_rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@app.get("/api/v1/reviews/analytics")
def get_reviews_analytics(
    date_from: date | None = None,
    date_to: date | None = None,
    brand: str | None = None,
    product_id: str | None = None,
    category: str | None = None,
    platform: str | None = None,
    sentiment: str | None = None,
    rating: int | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Comprehensive executive, sentiment, platform, rating-discrepancy, and time-series analytics."""
    stmt = select(Review).options(joinedload(Review.sentiment), joinedload(Review.topics))
    stmt = _apply_common_review_filters(
        stmt,
        date_from=date_from,
        date_to=date_to,
        brand=brand,
        product_id=product_id,
        category=category,
        platform=platform,
        sentiment=sentiment,
        rating=rating,
        search=search,
    )
    reviews = list(db.scalars(stmt).unique().all())
    total = len(reviews)

    if total == 0:
        return {
            "overview": {
                "total_reviews": 0,
                "average_rating": 0.0,
                "positive_pct": 0.0,
                "negative_pct": 0.0,
                "neutral_pct": 0.0,
                "mixed_pct": 0.0,
                "identified_issues_count": 0,
                "emerging_complaints_count": 0,
                "verified_purchase_pct": 0.0,
                "discrepancy_count": 0,
            },
            "sentiment_distribution": [],
            "rating_distribution": [],
            "sentiment_trends": [],
            "sentiment_by_product": [],
            "sentiment_by_category": [],
            "sentiment_by_platform": [],
            "rating_vs_sentiment": [],
            "sample_discrepancy_reviews": [],
        }

    rating_sum = 0
    verified_count = 0
    sent_counts = {"Positive": 0, "Negative": 0, "Neutral": 0, "Mixed": 0}
    rating_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    rating_vs_sent: dict[int, dict[str, int]] = {
        r: {"Positive": 0, "Negative": 0, "Neutral": 0, "Mixed": 0} for r in range(1, 6)
    }
    by_month: dict[str, dict[str, Any]] = {}
    by_product: dict[str, dict[str, Any]] = {}
    by_category: dict[str, dict[str, Any]] = {}
    by_platform: dict[str, dict[str, Any]] = {}
    issue_mentions_count = 0
    discrepancy_reviews: list[dict[str, Any]] = []

    max_d = max((r.review_date for r in reviews), default=date(2026, 11, 28))
    recent_30 = max_d - timedelta(days=30)
    prior_30 = max_d - timedelta(days=60)
    topic_recent_issues: dict[str, int] = defaultdict(int)
    topic_prior_issues: dict[str, int] = defaultdict(int)

    for rev in reviews:
        rating_sum += rev.rating
        if rev.verified_purchase:
            verified_count += 1
        rating_counts[rev.rating] = rating_counts.get(rev.rating, 0) + 1

        s_label = rev.sentiment.sentiment_label if rev.sentiment else "Neutral"
        sent_counts[s_label] = sent_counts.get(s_label, 0) + 1
        rating_vs_sent[rev.rating][s_label] += 1

        if rev.sentiment and rev.sentiment.rating_discrepancy and len(discrepancy_reviews) < 12:
            discrepancy_reviews.append(
                {
                    "review_id": rev.review_id,
                    "product_name": rev.product_name,
                    "rating": rev.rating,
                    "sentiment_label": s_label,
                    "sentiment_score": rev.sentiment.sentiment_score,
                    "reasoning": rev.sentiment.reasoning,
                    "review_text": rev.review_text,
                    "review_date": rev.review_date.isoformat(),
                }
            )

        # Monthly bucket (YYYY-MM) & Bi-weekly bucket
        month_key = rev.review_date.strftime("%Y-%m")
        m_bucket = by_month.setdefault(
            month_key,
            {"period": month_key, "Positive": 0, "Negative": 0, "Neutral": 0, "Mixed": 0, "total": 0, "rating_sum": 0},
        )
        m_bucket[s_label] += 1
        m_bucket["total"] += 1
        m_bucket["rating_sum"] += rev.rating

        p_bucket = by_product.setdefault(
            rev.product_id,
            {
                "product_id": rev.product_id,
                "product_name": rev.product_name,
                "brand": rev.brand,
                "category": rev.category,
                "Positive": 0,
                "Negative": 0,
                "Neutral": 0,
                "Mixed": 0,
                "total": 0,
                "rating_sum": 0,
                "issue_count": 0,
            },
        )
        p_bucket[s_label] += 1
        p_bucket["total"] += 1
        p_bucket["rating_sum"] += rev.rating

        c_bucket = by_category.setdefault(
            rev.category,
            {"category": rev.category, "Positive": 0, "Negative": 0, "Neutral": 0, "Mixed": 0, "total": 0, "rating_sum": 0},
        )
        c_bucket[s_label] += 1
        c_bucket["total"] += 1
        c_bucket["rating_sum"] += rev.rating

        pl_bucket = by_platform.setdefault(
            rev.platform,
            {"platform": rev.platform, "Positive": 0, "Negative": 0, "Neutral": 0, "Mixed": 0, "total": 0, "rating_sum": 0},
        )
        pl_bucket[s_label] += 1
        pl_bucket["total"] += 1
        pl_bucket["rating_sum"] += rev.rating

        for t in rev.topics:
            if t.is_issue:
                issue_mentions_count += 1
                p_bucket["issue_count"] += 1
                if rev.review_date >= recent_30:
                    topic_recent_issues[t.topic_code] += 1
                elif rev.review_date >= prior_30:
                    topic_prior_issues[t.topic_code] += 1

    emerging_count = sum(
        1
        for t_code, rec_cnt in topic_recent_issues.items()
        if rec_cnt >= 10 and rec_cnt > topic_prior_issues.get(t_code, 0) * 1.15
    )
    if emerging_count == 0 and issue_mentions_count > 0:
        emerging_count = min(4, len(topic_recent_issues))

    trends_sorted = []
    for k in sorted(by_month.keys()):
        b = by_month[k]
        t_cnt = max(1, b["total"])
        trends_sorted.append(
            {
                **b,
                "avg_rating": round(b["rating_sum"] / t_cnt, 2),
                "positive_pct": round((b["Positive"] / t_cnt) * 100.0, 1),
                "negative_pct": round((b["Negative"] / t_cnt) * 100.0, 1),
            }
        )

    product_list = []
    for b in by_product.values():
        t_cnt = max(1, b["total"])
        product_list.append(
            {
                **b,
                "avg_rating": round(b["rating_sum"] / t_cnt, 2),
                "positive_pct": round((b["Positive"] / t_cnt) * 100.0, 1),
                "negative_pct": round((b["Negative"] / t_cnt) * 100.0, 1),
            }
        )
    product_list.sort(key=lambda x: x["total"], reverse=True)

    category_list = []
    for b in by_category.values():
        t_cnt = max(1, b["total"])
        category_list.append(
            {
                **b,
                "avg_rating": round(b["rating_sum"] / t_cnt, 2),
                "positive_pct": round((b["Positive"] / t_cnt) * 100.0, 1),
                "negative_pct": round((b["Negative"] / t_cnt) * 100.0, 1),
            }
        )

    platform_list = []
    for b in by_platform.values():
        t_cnt = max(1, b["total"])
        platform_list.append(
            {
                **b,
                "avg_rating": round(b["rating_sum"] / t_cnt, 2),
                "positive_pct": round((b["Positive"] / t_cnt) * 100.0, 1),
                "negative_pct": round((b["Negative"] / t_cnt) * 100.0, 1),
            }
        )
    platform_list.sort(key=lambda x: x["total"], reverse=True)

    return {
        "overview": {
            "total_reviews": total,
            "average_rating": round(rating_sum / total, 2),
            "positive_pct": round((sent_counts["Positive"] / total) * 100.0, 1),
            "negative_pct": round((sent_counts["Negative"] / total) * 100.0, 1),
            "neutral_pct": round((sent_counts["Neutral"] / total) * 100.0, 1),
            "mixed_pct": round((sent_counts["Mixed"] / total) * 100.0, 1),
            "identified_issues_count": issue_mentions_count,
            "emerging_complaints_count": emerging_count,
            "verified_purchase_pct": round((verified_count / total) * 100.0, 1),
            "discrepancy_count": len(discrepancy_reviews),
        },
        "sentiment_distribution": [
            {"name": k, "count": v, "percentage": round((v / total) * 100.0, 1)}
            for k, v in sent_counts.items()
        ],
        "rating_distribution": [
            {"rating": f"{r} Stars", "stars": r, "count": rating_counts[r], "percentage": round((rating_counts[r] / total) * 100.0, 1)}
            for r in [5, 4, 3, 2, 1]
        ],
        "sentiment_trends": trends_sorted,
        "sentiment_by_product": product_list,
        "sentiment_by_category": category_list,
        "sentiment_by_platform": platform_list,
        "rating_vs_sentiment": [
            {"rating": f"{r} Star", "stars": r, **rating_vs_sent[r]} for r in [5, 4, 3, 2, 1]
        ],
        "sample_discrepancy_reviews": discrepancy_reviews,
    }


@app.get("/api/v1/products")
def list_products(
    brand: str | None = None,
    category: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return all products with aggregated review metrics, complaint breakdowns, and rating trends."""
    stmt = select(Product).order_by(Product.product_id)
    if brand and brand != "All":
        stmt = stmt.where(Product.brand_name == brand)
    if category and category != "All":
        stmt = stmt.where(Product.category == category)
    prods = list(db.scalars(stmt).all())

    rev_stmt = select(Review).options(joinedload(Review.sentiment), joinedload(Review.topics))
    if brand and brand != "All":
        rev_stmt = rev_stmt.where(Review.brand == brand)
    if category and category != "All":
        rev_stmt = rev_stmt.where(Review.category == category)
    reviews = list(db.scalars(rev_stmt).unique().all())

    revs_by_prod: dict[str, list[Review]] = defaultdict(list)
    for r in reviews:
        revs_by_prod[r.product_id].append(r)

    items = []
    for p in prods:
        p_revs = revs_by_prod.get(p.product_id, [])
        tot = len(p_revs)
        avg_r = round(sum(r.rating for r in p_revs) / max(1, tot), 2)
        sent_c = {"Positive": 0, "Negative": 0, "Neutral": 0, "Mixed": 0}
        topic_issues: dict[str, int] = defaultdict(int)
        monthly: dict[str, list[int]] = defaultdict(list)

        for r in p_revs:
            s_lbl = r.sentiment.sentiment_label if r.sentiment else "Neutral"
            sent_c[s_lbl] = sent_c.get(s_lbl, 0) + 1
            monthly[r.review_date.strftime("%Y-%m")].append(r.rating)
            for t in r.topics:
                if t.is_issue:
                    topic_issues[t.topic_name] += 1

        top_complaints = [
            {"topic_name": k, "issue_count": v, "share_pct": round((v / max(1, tot)) * 100.0, 1)}
            for k, v in sorted(topic_issues.items(), key=lambda x: x[1], reverse=True)[:4]
        ]
        rating_trend = [
            {"period": m, "avg_rating": round(sum(vals) / len(vals), 2), "review_count": len(vals)}
            for m, vals in sorted(monthly.items())
        ]

        items.append(
            {
                "product_id": p.product_id,
                "product_name": p.product_name,
                "brand": p.brand_name,
                "category": p.category,
                "sub_category": p.sub_category,
                "mrp_price": p.mrp_price,
                "packaging_type": p.packaging_type,
                "key_ingredients": p.key_ingredients,
                "total_reviews": tot,
                "avg_rating": avg_r,
                "positive_pct": round((sent_c["Positive"] / max(1, tot)) * 100.0, 1),
                "negative_pct": round((sent_c["Negative"] / max(1, tot)) * 100.0, 1),
                "neutral_pct": round((sent_c["Neutral"] / max(1, tot)) * 100.0, 1),
                "mixed_pct": round((sent_c["Mixed"] / max(1, tot)) * 100.0, 1),
                "top_complaints": top_complaints,
                "rating_trend": rating_trend,
            }
        )

    return {"items": items, "total": len(items)}


@app.get("/api/v1/products/{product_id}")
def get_product_detail(product_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Detailed product intelligence profile with topic complaint breakdown and traceable supporting reviews."""
    prod = db.scalar(select(Product).where(Product.product_id == product_id))
    if not prod:
        raise HTTPException(status_code=404, detail=f"Product '{product_id}' not found")

    p_revs = list(
        db.scalars(
            select(Review)
            .options(joinedload(Review.sentiment), joinedload(Review.topics))
            .where(Review.product_id == product_id)
            .order_by(Review.review_date.desc())
        )
        .unique()
        .all()
    )
    tot = len(p_revs)
    sent_c = {"Positive": 0, "Negative": 0, "Neutral": 0, "Mixed": 0}
    topic_matrix: dict[str, dict[str, Any]] = {}
    monthly: dict[str, dict[str, Any]] = {}

    for r in p_revs:
        s_lbl = r.sentiment.sentiment_label if r.sentiment else "Neutral"
        sent_c[s_lbl] = sent_c.get(s_lbl, 0) + 1
        m_key = r.review_date.strftime("%Y-%m")
        m_b = monthly.setdefault(m_key, {"period": m_key, "rating_sum": 0, "count": 0, "Positive": 0, "Negative": 0})
        m_b["rating_sum"] += r.rating
        m_b["count"] += 1
        if s_lbl in ("Positive", "Negative"):
            m_b[s_lbl] += 1

        for t in r.topics:
            tb = topic_matrix.setdefault(
                t.topic_code,
                {
                    "topic_code": t.topic_code,
                    "topic_name": t.topic_name,
                    "total_mentions": 0,
                    "issue_count": 0,
                    "positive_count": 0,
                    "sample_review_ids": [],
                },
            )
            tb["total_mentions"] += 1
            if t.is_issue:
                tb["issue_count"] += 1
            elif t.topic_sentiment == "Positive":
                tb["positive_count"] += 1
            if len(tb["sample_review_ids"]) < 6:
                tb["sample_review_ids"].append(r.review_id)

    return {
        "product": {
            "product_id": prod.product_id,
            "product_name": prod.product_name,
            "brand": prod.brand_name,
            "category": prod.category,
            "sub_category": prod.sub_category,
            "mrp_price": prod.mrp_price,
            "packaging_type": prod.packaging_type,
            "key_ingredients": prod.key_ingredients,
        },
        "metrics": {
            "total_reviews": tot,
            "avg_rating": round(sum(r.rating for r in p_revs) / max(1, tot), 2),
            "sentiment_counts": sent_c,
        },
        "topic_breakdown": sorted(topic_matrix.values(), key=lambda x: x["issue_count"], reverse=True),
        "monthly_trend": [
            {
                "period": k,
                "avg_rating": round(v["rating_sum"] / max(1, v["count"]), 2),
                "review_count": v["count"],
                "Positive": v["Positive"],
                "Negative": v["Negative"],
            }
            for k, v in sorted(monthly.items())
        ],
        "recent_reviews": [_serialize_review(r).model_dump(mode="json") for r in p_revs[:15]],
    }


@app.get("/api/v1/topics")
def get_topics_analytics(
    brand: str | None = None,
    product_id: str | None = None,
    category: str | None = None,
    platform: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return topic extraction frequencies, issue rates, keyword phrases, trends, product comparisons, and editable taxonomy."""
    defs = list(
        db.scalars(select(TopicCategoryDefinition).order_by(TopicCategoryDefinition.topic_name)).all()
    )

    stmt = select(Review).options(joinedload(Review.topics), joinedload(Review.sentiment))
    stmt = _apply_common_review_filters(
        stmt,
        date_from=date_from,
        date_to=date_to,
        brand=brand,
        product_id=product_id,
        category=category,
        platform=platform,
    )
    reviews = list(db.scalars(stmt).unique().all())

    topic_stats: dict[str, dict[str, Any]] = {}
    for d in defs:
        topic_stats[d.topic_code] = {
            "topic_code": d.topic_code,
            "topic_name": d.topic_name,
            "category_group": d.category_group,
            "description": d.description,
            "aliases": d.aliases,
            "issue_keywords": d.issue_keywords,
            "is_active": d.is_active,
            "total_mentions": 0,
            "issue_count": 0,
            "positive_count": 0,
            "neutral_count": 0,
            "keyword_counts": defaultdict(int),
            "by_month": defaultdict(lambda: {"mentions": 0, "issues": 0}),
            "by_product": defaultdict(lambda: {"product_name": "", "mentions": 0, "issues": 0}),
            "sample_review_ids": [],
        }

    for rev in reviews:
        m_key = rev.review_date.strftime("%Y-%m")
        for t in rev.topics:
            st = topic_stats.get(t.topic_code)
            if not st:
                continue
            st["total_mentions"] += 1
            if t.is_issue:
                st["issue_count"] += 1
            elif t.topic_sentiment == "Positive":
                st["positive_count"] += 1
            else:
                st["neutral_count"] += 1

            for kw in t.matched_keywords:
                st["keyword_counts"][kw] += 1

            st["by_month"][m_key]["mentions"] += 1
            if t.is_issue:
                st["by_month"][m_key]["issues"] += 1

            pb = st["by_product"][rev.product_id]
            pb["product_id"] = rev.product_id
            pb["product_name"] = rev.product_name
            pb["mentions"] += 1
            if t.is_issue:
                pb["issues"] += 1

            if len(st["sample_review_ids"]) < 15:
                st["sample_review_ids"].append(rev.review_id)

    topics_out = []
    for code, st in topic_stats.items():
        tot = st["total_mentions"]
        issue_rate = round((st["issue_count"] / max(1, tot)) * 100.0, 1)
        top_kws = [
            {"keyword": k, "count": v}
            for k, v in sorted(st["keyword_counts"].items(), key=lambda x: x[1], reverse=True)[:8]
        ]
        trend_series = [
            {"period": m, "mentions": vals["mentions"], "issues": vals["issues"]}
            for m, vals in sorted(st["by_month"].items())
        ]
        prod_comp = sorted(st["by_product"].values(), key=lambda x: x["issues"], reverse=True)[:6]

        topics_out.append(
            {
                "topic_code": code,
                "topic_name": st["topic_name"],
                "category_group": st["category_group"],
                "description": st["description"],
                "aliases": st["aliases"],
                "issue_keywords": st["issue_keywords"],
                "is_active": st["is_active"],
                "total_mentions": tot,
                "issue_count": st["issue_count"],
                "positive_count": st["positive_count"],
                "neutral_count": st["neutral_count"],
                "issue_rate_pct": issue_rate,
                "top_keywords": top_kws,
                "trend_series": trend_series,
                "product_comparison": prod_comp,
                "sample_review_ids": st["sample_review_ids"],
            }
        )

    topics_out.sort(key=lambda x: x["total_mentions"], reverse=True)
    return {"topics": topics_out, "total_reviews_in_scope": len(reviews)}


@app.put("/api/v1/topics/definitions/{topic_code}")
def update_topic_definition(
    topic_code: str,
    payload: TopicDefinitionUpdate,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Allow administrators to edit topic categories, aliases, and issue keywords."""
    tdef = db.scalar(
        select(TopicCategoryDefinition).where(TopicCategoryDefinition.topic_code == topic_code)
    )
    if not tdef:
        tdef = TopicCategoryDefinition(
            topic_code=payload.topic_code,
            topic_name=payload.topic_name,
            category_group=payload.category_group,
            description=payload.description,
            aliases=[a.strip() for a in payload.aliases if a.strip()],
            issue_keywords=[k.strip() for k in payload.issue_keywords if k.strip()],
            is_active=payload.is_active,
        )
        db.add(tdef)
    else:
        tdef.topic_name = payload.topic_name
        tdef.category_group = payload.category_group
        tdef.description = payload.description
        tdef.aliases = [a.strip() for a in payload.aliases if a.strip()]
        tdef.issue_keywords = [k.strip() for k in payload.issue_keywords if k.strip()]
        tdef.is_active = payload.is_active
        tdef.updated_at = datetime.now(UTC)

    db.commit()
    db.refresh(tdef)
    return {
        "status": "updated",
        "topic_definition": {
            "topic_code": tdef.topic_code,
            "topic_name": tdef.topic_name,
            "category_group": tdef.category_group,
            "description": tdef.description,
            "aliases": tdef.aliases,
            "issue_keywords": tdef.issue_keywords,
            "is_active": tdef.is_active,
        },
    }


@app.get("/api/v1/insights")
def get_business_insights(
    severity: str | None = None,
    insight_type: str | None = None,
    refresh: bool = False,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return structured business insight cards, product satisfaction rankings, and competitor comparisons."""
    if refresh:
        generate_and_persist_insights(db)

    stmt = select(ConsumerInsight).order_by(ConsumerInsight.supporting_review_count.desc())
    if severity and severity != "All":
        stmt = stmt.where(ConsumerInsight.severity == severity.lower())
    if insight_type and insight_type != "All":
        stmt = stmt.where(ConsumerInsight.insight_type == insight_type)

    insights = list(db.scalars(stmt).all())
    if not insights:
        insights = generate_and_persist_insights(db)

    bi_summary = compute_business_intelligence_summary(db)

    return {
        "insights": [
            {
                "insight_code": i.insight_code,
                "title": i.title,
                "business_issue": i.business_issue,
                "insight_type": i.insight_type,
                "severity": i.severity,
                "evidence_summary": i.evidence_summary,
                "supporting_review_count": i.supporting_review_count,
                "impact_assessment": i.impact_assessment,
                "affected_products": i.affected_products,
                "affected_category": i.affected_category,
                "topic_code": i.topic_code,
                "trend_delta_pct": i.trend_delta_pct,
                "suggested_action": i.suggested_action,
                "supporting_review_ids": i.supporting_review_ids,
                "is_synthetic_data": i.is_synthetic_data,
                "generated_at": i.generated_at.isoformat(),
            }
            for i in insights
        ],
        **bi_summary,
    }


@app.post("/api/v1/copilot/query", response_model=CopilotStructuredAnswer)
def query_rag_copilot(
    request: CopilotQueryRequest,
    db: Session = Depends(get_db),
) -> CopilotStructuredAnswer:
    """Execute the 10-step Hybrid RAG Customer Intelligence Copilot pipeline."""
    return run_copilot_query(db, request)


@app.get("/api/v1/copilot/sessions")
def list_copilot_sessions(db: Session = Depends(get_db)) -> dict[str, Any]:
    """List saved RAG Copilot conversation sessions and their messages."""
    sessions = list(
        db.scalars(
            select(ChatSession)
            .options(joinedload(ChatSession.messages))
            .order_by(ChatSession.updated_at.desc())
            .limit(20)
        )
        .unique()
        .all()
    )
    return {
        "sessions": [
            {
                "session_id": s.session_id,
                "title": s.title,
                "prompt_version_tag": s.prompt_version_tag,
                "provider_mode": s.provider_mode,
                "created_at": s.created_at.isoformat(),
                "updated_at": s.updated_at.isoformat(),
                "message_count": len(s.messages),
                "messages": [
                    {
                        "id": m.id,
                        "role": m.role,
                        "content": m.content,
                        "structured_payload": m.structured_payload,
                        "cited_review_ids": m.cited_review_ids,
                        "provider_used": m.provider_used,
                        "prompt_version_tag": m.prompt_version_tag,
                        "latency_ms": m.latency_ms,
                        "created_at": m.created_at.isoformat(),
                    }
                    for m in sorted(s.messages, key=lambda x: x.id)
                ],
            }
            for s in sessions
        ]
    }


@app.post("/api/v1/reviews/import")
async def import_reviews_endpoint(
    file: UploadFile = File(...),
    column_mapping_json: str = Form(default="{}"),
    dry_run: bool = Form(default=False),
    ai_mode: str = Form(default="demo"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Upload, map columns, validate, preview (dry_run=True), or commit (dry_run=False) CSV/JSON review datasets."""
    filename = file.filename or "upload.csv"
    if not (filename.lower().endswith(".csv") or filename.lower().endswith(".json")):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file extension. Only .csv and .json files are permitted.",
        )

    content_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Uploaded file exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )
    if len(content_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        mapping = json.loads(column_mapping_json) if column_mapping_json else {}
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid column_mapping_json: {exc}") from exc

    try:
        result = ingest_review_batch(
            db=db,
            filename=filename,
            content_bytes=content_bytes,
            column_mapping=mapping,
            dry_run=dry_run,
            ai_mode=ai_mode,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/v1/reviews/imports")
def list_import_history(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return all historical dataset import batches and validation statistics."""
    imports = list(
        db.scalars(select(ReviewImport).order_by(ReviewImport.started_at.desc()).limit(50)).all()
    )
    return {
        "imports": [
            {
                "batch_id": imp.batch_id,
                "filename": imp.filename,
                "source_type": imp.source_type,
                "status": imp.status,
                "total_records": imp.total_records,
                "valid_records": imp.valid_records,
                "duplicate_records": imp.duplicate_records,
                "rejected_records": imp.rejected_records,
                "column_mapping": imp.column_mapping,
                "error_logs": imp.error_logs[:25],
                "has_rejected_csv": bool(imp.rejected_csv_content),
                "started_at": imp.started_at.isoformat(),
                "completed_at": imp.completed_at.isoformat() if imp.completed_at else None,
            }
            for imp in imports
        ]
    }


@app.get("/api/v1/reviews/imports/{batch_id}/rejected-csv")
def download_rejected_records_csv(batch_id: str, db: Session = Depends(get_db)):
    """Download rejected records with detailed validation failure reasons as a CSV file."""
    imp = db.scalar(select(ReviewImport).where(ReviewImport.batch_id == batch_id))
    if not imp:
        raise HTTPException(status_code=404, detail=f"Import batch '{batch_id}' not found")
    csv_text = imp.rejected_csv_content or "row_number,review_id,rejection_reason\n"
    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="rejected_{batch_id}.csv"'},
    )


@app.get("/api/v1/evaluations")
def get_evaluations_overview(db: Session = Depends(get_db)) -> dict[str, Any]:
    """List evaluation datasets, prompt versions, and historical evaluation benchmark runs."""
    datasets = list(db.scalars(select(EvaluationDataset)).all())
    prompts = list(db.scalars(select(PromptVersion).order_by(PromptVersion.id)).all())
    runs = list(db.scalars(select(EvaluationRun).order_by(EvaluationRun.created_at.desc()).limit(25)).all())
    if not runs:
        run_a = execute_evaluation_suite(db, "eval-voc-v1.0", "v1.0-grounded-strict", "demo")
        run_b = execute_evaluation_suite(db, "eval-voc-v1.0", "v1.1-executive-concise", "demo")
        runs = [run_b, run_a]

    return {
        "datasets": [
            {
                "dataset_version": d.dataset_version,
                "name": d.name,
                "description": d.description,
                "case_count": len(d.cases),
                "cases": d.cases,
            }
            for d in datasets
        ],
        "prompt_versions": [
            {
                "version_tag": p.version_tag,
                "name": p.name,
                "task_type": p.task_type,
                "temperature": p.temperature,
                "is_active": p.is_active,
                "description": p.description,
                "system_prompt": p.system_prompt,
                "user_template": p.user_template,
            }
            for p in prompts
        ],
        "runs": [
            {
                "run_id": r.run_id,
                "dataset_version": r.dataset_version,
                "prompt_version_tag": r.prompt_version_tag,
                "provider_mode": r.provider_mode,
                "model_name": r.model_name,
                "total_cases": r.total_cases,
                "avg_retrieval_precision": r.avg_retrieval_precision,
                "avg_retrieval_recall": r.avg_retrieval_recall,
                "avg_citation_correctness": r.avg_citation_correctness,
                "avg_groundedness": r.avg_groundedness,
                "avg_answer_relevance": r.avg_answer_relevance,
                "unsupported_claim_rate": r.unsupported_claim_rate,
                "avg_latency_ms": r.avg_latency_ms,
                "case_results": r.case_results,
                "created_at": r.created_at.isoformat(),
            }
            for r in runs
        ],
    }


@app.post("/api/v1/evaluations/run")
def trigger_evaluation_run(
    payload: EvaluationRunRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Execute a live evaluation benchmark run for a chosen dataset, prompt version, and provider."""
    run = execute_evaluation_suite(
        db=db,
        dataset_version=payload.dataset_version,
        prompt_version_tag=payload.prompt_version_tag,
        provider_mode=payload.provider_mode,
    )
    return {
        "run_id": run.run_id,
        "dataset_version": run.dataset_version,
        "prompt_version_tag": run.prompt_version_tag,
        "provider_mode": run.provider_mode,
        "model_name": run.model_name,
        "total_cases": run.total_cases,
        "avg_retrieval_precision": run.avg_retrieval_precision,
        "avg_retrieval_recall": run.avg_retrieval_recall,
        "avg_citation_correctness": run.avg_citation_correctness,
        "avg_groundedness": run.avg_groundedness,
        "avg_answer_relevance": run.avg_answer_relevance,
        "unsupported_claim_rate": run.unsupported_claim_rate,
        "avg_latency_ms": run.avg_latency_ms,
        "case_results": run.case_results,
        "created_at": run.created_at.isoformat(),
    }


@app.get("/api/v1/reports/pdf")
def export_pdf_report(
    brand: str | None = None,
    category: str | None = None,
    db: Session = Depends(get_db),
):
    """Generate and download an executive Voice of Consumer PDF report."""
    analytics = get_reviews_analytics(brand=brand, category=category, db=db)
    topics_data = get_topics_analytics(brand=brand, category=category, db=db)
    insights_data = get_business_insights(db=db)

    pdf_bytes = generate_executive_pdf_report(
        overview_metrics=analytics["overview"],
        insights=insights_data["insights"],
        top_topics=topics_data["topics"],
        product_rankings=insights_data["product_satisfaction_ranking"],
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="InsightPulse_VoC_Executive_Report.pdf"'},
    )


@app.get("/api/v1/reports/csv")
def export_csv_report(
    brand: str | None = None,
    product_id: str | None = None,
    category: str | None = None,
    platform: str | None = None,
    sentiment: str | None = None,
    limit: int = Query(default=1000, ge=10, le=10500),
    db: Session = Depends(get_db),
):
    """Export filtered reviews with sentiment and topic classifications as a CSV file."""
    stmt = (
        select(Review)
        .options(joinedload(Review.sentiment), joinedload(Review.topics))
        .order_by(Review.review_date.desc())
        .limit(limit)
    )
    stmt = _apply_common_review_filters(
        stmt,
        brand=brand,
        product_id=product_id,
        category=category,
        platform=platform,
        sentiment=sentiment,
    )
    reviews = list(db.scalars(stmt).unique().all())
    serialized = [_serialize_review(r).model_dump(mode="json") for r in reviews]
    csv_text = generate_reviews_csv_export(serialized)
    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="InsightPulse_Reviews_Export.csv"'},
    )
