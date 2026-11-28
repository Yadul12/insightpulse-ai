"""Data Ingestion Engine supporting CSV, JSON, Column Mapping, Validation, Deduplication, and Adapters."""

from __future__ import annotations

import csv
import io
import json
import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Brand,
    Product,
    Review,
    ReviewEmbedding,
    ReviewImport,
    ReviewSentiment,
    ReviewTopic,
    TopicCategoryDefinition,
)
from app.services.nlp_engine import (
    classify_sentiment_baseline,
    classify_sentiment_llm,
    compute_content_hash,
    compute_embedding_64d,
    extract_topics_for_review,
    normalize_review_text,
)

REQUIRED_REVIEW_FIELDS = [
    "review_id",
    "product_id",
    "product_name",
    "brand",
    "rating",
    "review_text",
    "review_date",
    "platform",
    "verified_purchase",
    "helpful_votes",
    "category",
    "language",
]

COLUMN_SYNONYMS: dict[str, list[str]] = {
    "review_id": ["review_id", "id", "reviewid", "feedback_id", "comment_id"],
    "product_id": ["product_id", "sku", "productid", "item_id", "asin"],
    "product_name": ["product_name", "product", "item_name", "title", "sku_name"],
    "brand": ["brand", "brand_name", "manufacturer", "label"],
    "rating": ["rating", "stars", "star_rating", "score", "review_rating"],
    "review_text": ["review_text", "text", "comment", "body", "feedback", "review", "content"],
    "review_date": ["review_date", "date", "created_at", "timestamp", "posted_date"],
    "platform": ["platform", "source", "channel", "marketplace", "store"],
    "verified_purchase": ["verified_purchase", "verified", "is_verified", "verified_buyer"],
    "helpful_votes": ["helpful_votes", "helpful", "upvotes", "likes", "votes"],
    "category": ["category", "product_category", "department", "vertical"],
    "language": ["language", "lang", "locale"],
}


def auto_detect_column_mapping(headers: list[str]) -> dict[str, str]:
    """Automatically map uploaded file column headers to canonical schema fields."""
    mapping: dict[str, str] = {}
    lower_to_orig = {h.strip().lower(): h.strip() for h in headers if h.strip()}

    for canonical, synonyms in COLUMN_SYNONYMS.items():
        for syn in synonyms:
            if syn in lower_to_orig:
                mapping[canonical] = lower_to_orig[syn]
                break
    return mapping


def parse_uploaded_records(content_bytes: bytes, filename: str) -> tuple[list[str], list[dict[str, Any]], str]:
    """Parse CSV or JSON upload into headers, list of raw row dicts, and source_type."""
    lower_name = filename.lower()
    text_content = content_bytes.decode("utf-8-sig", errors="replace")

    if lower_name.endswith(".json"):
        parsed = json.loads(text_content)
        if isinstance(parsed, dict) and "reviews" in parsed:
            rows = parsed["reviews"]
        elif isinstance(parsed, list):
            rows = parsed
        else:
            raise ValueError("JSON upload must be an array of review objects or {'reviews': [...]}")
        if not rows:
            return [], [], "json"
        headers = list(rows[0].keys())
        return headers, rows, "json"

    # Default CSV parsing
    reader = csv.DictReader(io.StringIO(text_content))
    headers = list(reader.fieldnames or [])
    rows = [dict(r) for r in reader]
    return headers, rows, "csv"


def parse_flexible_date(val: Any) -> date | None:
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    if not val:
        return None
    s = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%Y/%m/%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def parse_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return True
    s = str(val).strip().lower()
    return s in {"true", "1", "yes", "y", "verified", "t"}


def validate_and_transform_rows(
    raw_rows: list[dict[str, Any]],
    column_mapping: dict[str, str],
    existing_review_ids: set[str],
    existing_hashes: set[str],
) -> dict[str, Any]:
    """Validate mapped rows, detect duplicates, handle missing optional fields, and log rejections."""
    valid_records: list[dict[str, Any]] = []
    rejected_rows: list[dict[str, Any]] = []
    error_logs: list[dict[str, Any]] = []
    seen_ids = set(existing_review_ids)
    seen_hashes = set(existing_hashes)
    duplicate_count = 0

    for idx, raw in enumerate(raw_rows, start=1):
        mapped: dict[str, Any] = {}
        for target_field in REQUIRED_REVIEW_FIELDS:
            src_col = column_mapping.get(target_field, target_field)
            mapped[target_field] = raw.get(src_col)

        reasons: list[str] = []

        # Review text check
        raw_text = str(mapped.get("review_text") or "").strip()
        norm_text = normalize_review_text(raw_text)
        if len(norm_text) < 5:
            reasons.append("Missing or too-short review_text (minimum 5 characters)")

        # Product ID / Name check
        product_id = str(mapped.get("product_id") or "").strip()
        product_name = str(mapped.get("product_name") or "").strip()
        if not product_id and product_name:
            slug = "".join(ch if ch.isalnum() else "-" for ch in product_name.upper()).strip("-")[:16]
            product_id = f"PRD-{slug}"
        if not product_id:
            reasons.append("Missing product_id and product_name")
        if not product_name:
            product_name = product_id

        # Brand check
        brand = str(mapped.get("brand") or "InsightPulse Labs").strip()
        if not brand:
            brand = "InsightPulse Labs"

        # Rating validation
        raw_rating = mapped.get("rating")
        rating_val: int | None = None
        try:
            if raw_rating is not None and str(raw_rating).strip() != "":
                rating_val = int(round(float(str(raw_rating).strip())))
                if not (1 <= rating_val <= 5):
                    reasons.append(f"Invalid rating '{raw_rating}' (must be between 1 and 5)")
            else:
                reasons.append("Missing rating")
        except (ValueError, TypeError):
            reasons.append(f"Non-numeric rating '{raw_rating}'")

        # Date validation
        parsed_date = parse_flexible_date(mapped.get("review_date"))
        if parsed_date is None:
            reasons.append(f"Invalid or missing review_date '{mapped.get('review_date')}'")

        # Review ID generation or validation
        review_id = str(mapped.get("review_id") or "").strip()
        if not review_id:
            review_id = f"REV-IMP-{uuid.uuid4().hex[:10].upper()}"

        if reasons:
            err_entry = {
                "row_number": idx,
                "review_id": review_id,
                "reasons": "; ".join(reasons),
                "raw_record": raw,
            }
            error_logs.append(err_entry)
            rejected_copy = dict(raw)
            rejected_copy["rejection_reason"] = "; ".join(reasons)
            rejected_rows.append(rejected_copy)
            continue

        assert rating_val is not None and parsed_date is not None
        c_hash = compute_content_hash(product_id, norm_text, parsed_date.isoformat())

        if review_id in seen_ids or c_hash in seen_hashes:
            duplicate_count += 1
            dup_reason = "Duplicate review_id" if review_id in seen_ids else "Duplicate review content hash"
            error_logs.append(
                {
                    "row_number": idx,
                    "review_id": review_id,
                    "reasons": dup_reason,
                    "raw_record": raw,
                }
            )
            rejected_copy = dict(raw)
            rejected_copy["rejection_reason"] = dup_reason
            rejected_rows.append(rejected_copy)
            continue

        seen_ids.add(review_id)
        seen_hashes.add(c_hash)

        platform = str(mapped.get("platform") or "Direct Webstore").strip() or "Direct Webstore"
        category = str(mapped.get("category") or "Skincare").strip() or "Skincare"
        language = str(mapped.get("language") or "en").strip().lower() or "en"
        verified = parse_bool(mapped.get("verified_purchase"))
        try:
            helpful = max(0, int(float(str(mapped.get("helpful_votes") or 0).strip())))
        except (ValueError, TypeError):
            helpful = 0

        valid_records.append(
            {
                "review_id": review_id,
                "product_id": product_id,
                "product_name": product_name,
                "brand": brand,
                "rating": rating_val,
                "review_text": raw_text,
                "normalized_text": norm_text,
                "content_hash": c_hash,
                "review_date": parsed_date,
                "platform": platform,
                "verified_purchase": verified,
                "helpful_votes": helpful,
                "category": category,
                "language": language,
            }
        )

    # Build downloadable CSV for rejected records
    rejected_csv = ""
    if rejected_rows:
        out_io = io.StringIO()
        fieldnames = list(rejected_rows[0].keys())
        writer = csv.DictWriter(out_io, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rejected_rows)
        rejected_csv = out_io.getvalue()

    return {
        "total_records": len(raw_rows),
        "valid_records": valid_records,
        "duplicate_count": duplicate_count,
        "rejected_count": len(rejected_rows),
        "error_logs": error_logs[:250],
        "rejected_csv_content": rejected_csv,
    }


def ingest_review_batch(
    db: Session,
    filename: str,
    content_bytes: bytes,
    column_mapping: dict[str, str] | None = None,
    dry_run: bool = False,
    ai_mode: str = "demo",
) -> dict[str, Any]:
    """Validate, preview (if dry_run), or commit an uploaded CSV/JSON batch into PostgreSQL."""
    headers, raw_rows, source_type = parse_uploaded_records(content_bytes, filename)
    effective_mapping = auto_detect_column_mapping(headers)
    if column_mapping:
        for k, v in column_mapping.items():
            if v and v.strip():
                effective_mapping[k] = v.strip()

    existing_ids = set(db.scalars(select(Review.review_id)).all())
    existing_hashes = set(db.scalars(select(Review.content_hash)).all())

    validation = validate_and_transform_rows(
        raw_rows=raw_rows,
        column_mapping=effective_mapping,
        existing_review_ids=existing_ids,
        existing_hashes=existing_hashes,
    )

    batch_id = f"IMP-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"

    if dry_run:
        return {
            "batch_id": batch_id,
            "filename": filename,
            "source_type": source_type,
            "dry_run": True,
            "detected_headers": headers,
            "column_mapping": effective_mapping,
            "total_records": validation["total_records"],
            "valid_count": len(validation["valid_records"]),
            "duplicate_count": validation["duplicate_count"],
            "rejected_count": validation["rejected_count"],
            "preview_valid": [
                {**r, "review_date": r["review_date"].isoformat()} for r in validation["valid_records"][:10]
            ],
            "error_logs": validation["error_logs"][:50],
        }

    # Persist import record
    import_rec = ReviewImport(
        batch_id=batch_id,
        filename=filename,
        source_type=source_type,
        status="processing",
        total_records=validation["total_records"],
        valid_records=len(validation["valid_records"]),
        duplicate_records=validation["duplicate_count"],
        rejected_records=validation["rejected_count"],
        column_mapping=effective_mapping,
        error_logs=validation["error_logs"],
        rejected_csv_content=validation["rejected_csv_content"],
    )
    db.add(import_rec)
    db.flush()

    # Load active topic definitions
    topic_defs_rows = db.scalars(select(TopicCategoryDefinition)).all()
    topic_defs = [
        {
            "topic_code": t.topic_code,
            "topic_name": t.topic_name,
            "category_group": t.category_group,
            "aliases": t.aliases,
            "issue_keywords": t.issue_keywords,
            "is_active": t.is_active,
        }
        for t in topic_defs_rows
    ]

    known_brands = {b.name: b for b in db.scalars(select(Brand)).all()}
    known_products = {p.product_id: p for p in db.scalars(select(Product)).all()}

    for rec in validation["valid_records"]:
        b_name = rec["brand"]
        if b_name not in known_brands:
            b_code = "BRD-" + "".join(c for c in b_name.upper() if c.isalnum())[:12] + "-" + uuid.uuid4().hex[:4].upper()
            new_brand = Brand(
                brand_code=b_code,
                name=b_name,
                market_segment="Consumer Personal Care",
                is_portfolio_brand=True,
            )
            db.add(new_brand)
            db.flush()
            known_brands[b_name] = new_brand

        p_id = rec["product_id"]
        if p_id not in known_products:
            new_prod = Product(
                product_id=p_id,
                product_name=rec["product_name"],
                brand_id=known_brands[b_name].id,
                brand_name=b_name,
                category=rec["category"],
                sub_category="Uploaded SKU",
                mrp_price=449.0,
            )
            db.add(new_prod)
            db.flush()
            known_products[p_id] = new_prod

        rev_obj = Review(
            review_id=rec["review_id"],
            import_id=import_rec.id,
            product_id=p_id,
            product_name=rec["product_name"],
            brand=b_name,
            rating=rec["rating"],
            review_text=rec["review_text"],
            normalized_text=rec["normalized_text"],
            content_hash=rec["content_hash"],
            review_date=rec["review_date"],
            platform=rec["platform"],
            verified_purchase=rec["verified_purchase"],
            helpful_votes=rec["helpful_votes"],
            category=rec["category"],
            language=rec["language"],
            is_synthetic=False,
        )
        db.add(rev_obj)

        # Sentiment classification
        if ai_mode == "openai":
            sent_res = classify_sentiment_llm(rec["review_text"], rec["rating"])
        else:
            sent_res = classify_sentiment_baseline(rec["review_text"], rec["rating"])

        db.add(
            ReviewSentiment(
                review_id=rec["review_id"],
                sentiment_label=sent_res["sentiment_label"],
                sentiment_score=sent_res["sentiment_score"],
                confidence=sent_res["confidence"],
                provider=sent_res["provider"],
                model_name=sent_res["model_name"],
                rating_discrepancy=sent_res["rating_discrepancy"],
                reasoning=sent_res["reasoning"],
            )
        )

        # Topic extraction
        topics = extract_topics_for_review(
            rec["review_text"],
            sent_res["sentiment_label"],
            rec["rating"],
            topic_defs or None,
        )
        for t_item in topics:
            db.add(
                ReviewTopic(
                    review_id=rec["review_id"],
                    topic_code=t_item["topic_code"],
                    topic_name=t_item["topic_name"],
                    category_group=t_item["category_group"],
                    is_issue=t_item["is_issue"],
                    matched_keywords=t_item["matched_keywords"],
                    extracted_phrase=t_item["extracted_phrase"],
                    relevance_score=t_item["relevance_score"],
                    topic_sentiment=t_item["topic_sentiment"],
                )
            )

        # Vector embedding
        emb_vec = compute_embedding_64d(
            f"{rec['product_name']} {rec['category']} {rec['review_text']}"
        )
        db.add(
            ReviewEmbedding(
                review_id=rec["review_id"],
                provider="deterministic_semantic_v1",
                model_name="voc-embed-64d-v1",
                dimension=64,
                embedding=emb_vec,
            )
        )

    import_rec.status = "completed"
    import_rec.completed_at = datetime.now(UTC)
    db.commit()

    return {
        "batch_id": import_rec.batch_id,
        "filename": import_rec.filename,
        "source_type": import_rec.source_type,
        "status": import_rec.status,
        "dry_run": False,
        "detected_headers": headers,
        "column_mapping": effective_mapping,
        "total_records": import_rec.total_records,
        "valid_count": import_rec.valid_records,
        "duplicate_count": import_rec.duplicate_records,
        "rejected_count": import_rec.rejected_records,
        "error_logs": import_rec.error_logs[:50],
    }
