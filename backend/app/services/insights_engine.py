"""Business Insights Engine translating customer feedback into evidence-backed operational intelligence."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Brand, ConsumerInsight, Product, Review


def generate_and_persist_insights(db: Session) -> list[ConsumerInsight]:
    """Analyze the review corpus and refresh structured business insight cards in PostgreSQL."""
    reviews = list(
        db.scalars(
            select(Review).options(joinedload(Review.sentiment), joinedload(Review.topics))
        )
        .unique()
        .all()
    )
    if not reviews:
        return []

    max_date = max((r.review_date for r in reviews), default=date(2026, 11, 28))
    recent_cutoff = max_date - timedelta(days=30)
    prior_cutoff = max_date - timedelta(days=60)

    # Group issue occurrences by (topic_code, product_id)
    topic_issue_reviews: dict[str, list[Review]] = defaultdict(list)
    topic_recent_counts: dict[str, int] = defaultdict(int)
    topic_prior_counts: dict[str, int] = defaultdict(int)
    topic_names: dict[str, str] = {}

    for rev in reviews:
        for t in rev.topics:
            topic_names[t.topic_code] = t.topic_name
            if t.is_issue:
                topic_issue_reviews[t.topic_code].append(rev)
                if rev.review_date >= recent_cutoff:
                    topic_recent_counts[t.topic_code] += 1
                elif rev.review_date >= prior_cutoff:
                    topic_prior_counts[t.topic_code] += 1

    action_blueprints: dict[str, dict[str, str]] = {
        "packaging_quality": {
            "title": "Pump Dispenser Failure & Cap Breakage Spike on Serum & Lotion SKUs",
            "insight_type": "emerging_complaint",
            "severity": "critical",
            "action": (
                "Replace current spring-actuator pump assembly with lockable high-viscosity airless pumps "
                "and run 50-cycle actuation QC tests prior to batch release."
            ),
        },
        "product_leakage": {
            "title": "In-Transit Liquid Seepage & Unsealed Cap Complaints Across Marketplace Orders",
            "insight_type": "quality_alert",
            "severity": "high",
            "action": (
                "Mandate induction foil inner seals and shrink-band neck wraps for all liquid cleansers, toners, and hair oils."
            ),
        },
        "skin_irritation": {
            "title": "Dermal Sensitivity & Redness Reports on High-Active Exfoliating & Vitamin C Formulas",
            "insight_type": "quality_alert",
            "severity": "critical",
            "action": (
                "Buffer active formulation pH to >= 4.2, incorporate 1% Panthenol + Allantoin soothing complex, "
                "and add front-of-pack patch test instructions."
            ),
        },
        "texture_absorption": {
            "title": "White Cast & Pilling Under Makeup Reported in Sunscreen & Gel Moisturizer Lines",
            "insight_type": "improvement_opportunity",
            "severity": "medium",
            "action": (
                "Re-balance silicone elastomer dispersion and micronized UV filter particle size to eliminate pilling during layering."
            ),
        },
        "product_fragrance": {
            "title": "Polarized Consumer Feedback on Strong Synthetic Fragrance Intensity",
            "insight_type": "preference_trend",
            "severity": "medium",
            "action": (
                "Reduce added parfum concentration by 40% in facial leave-on SKUs and introduce a dedicated Fragrance-Free SKU option."
            ),
        },
        "delivery_experience": {
            "title": "Damaged Outer Cartons & Courier Delays on Third-Party Marketplace Shipments",
            "insight_type": "emerging_complaint",
            "severity": "medium",
            "action": (
                "Upgrade outer mailer specification to 3-ply ECT-32 corrugated boxes and review SLA adherence with regional courier hubs."
            ),
        },
        "pricing_value": {
            "title": "Price-to-Volume Perception Pressure on 30ml Specialty Serums",
            "insight_type": "competitor_gap",
            "severity": "low",
            "action": (
                "Launch 50ml value size and eco-refill twin packs to strengthen repeat-purchase unit economics against benchmark competitors."
            ),
        },
    }

    # Clear existing insights and rebuild deterministically from actual review records
    existing = list(db.scalars(select(ConsumerInsight)).all())
    for ex in existing:
        db.delete(ex)
    db.flush()

    created_insights: list[ConsumerInsight] = []
    idx_counter = 1

    for t_code, bp in action_blueprints.items():
        issue_revs = topic_issue_reviews.get(t_code, [])
        if not issue_revs:
            continue

        recent_c = topic_recent_counts.get(t_code, 0)
        prior_c = max(1, topic_prior_counts.get(t_code, 1))
        delta_pct = round(((recent_c - prior_c) / prior_c) * 100.0, 1)

        # Group by product
        prod_counts: dict[str, dict[str, Any]] = {}
        for r in issue_revs:
            entry = prod_counts.setdefault(
                r.product_id,
                {"product_id": r.product_id, "product_name": r.product_name, "brand": r.brand, "count": 0},
            )
            entry["count"] += 1

        top_affected = sorted(prod_counts.values(), key=lambda x: x["count"], reverse=True)[:4]
        top_cat = issue_revs[0].category if issue_revs else "Skincare"
        sample_ids = [r.review_id for r in sorted(issue_revs, key=lambda x: x.review_date, reverse=True)[:12]]

        avg_issue_rating = round(sum(r.rating for r in issue_revs) / len(issue_revs), 2)
        t_name = topic_names.get(t_code, t_code)

        insight = ConsumerInsight(
            insight_code=f"INS-{idx_counter:03d}-{t_code[:8].upper()}",
            title=bp["title"],
            business_issue=(
                f"{len(issue_revs)} verified customer reviews report issues with {t_name}, concentrated in "
                f"{', '.join(p['product_name'] for p in top_affected[:2])}."
            ),
            insight_type=bp["insight_type"],
            severity=bp["severity"],
            evidence_summary=(
                f"Supporting reviews average {avg_issue_rating}/5.0 stars. Recent 30-day volume is {recent_c} mentions "
                f"({delta_pct:+.1f}% vs prior 30-day baseline). Traceable directly to review records {', '.join(sample_ids[:5])}."
            ),
            supporting_review_count=len(issue_revs),
            impact_assessment=(
                f"Observed correlation with lower star ratings (avg {avg_issue_rating}/5 vs portfolio baseline) "
                f"across {len(prod_counts)} SKUs. Addressing this quality friction directly targets repeat-buyer satisfaction "
                "(note: observational correlation; no financial revenue projection is extrapolated)."
            ),
            affected_products=top_affected,
            affected_category=top_cat,
            topic_code=t_code,
            trend_delta_pct=delta_pct,
            suggested_action=bp["action"],
            supporting_review_ids=sample_ids,
            is_synthetic_data=True,
        )
        db.add(insight)
        created_insights.append(insight)
        idx_counter += 1

    db.commit()
    return created_insights


def compute_business_intelligence_summary(db: Session) -> dict[str, Any]:
    """Compute product satisfaction rankings, competitor benchmarks, quality indicators, and emerging trends."""
    reviews = list(
        db.scalars(
            select(Review).options(joinedload(Review.sentiment), joinedload(Review.topics))
        )
        .unique()
        .all()
    )
    products = {p.product_id: p for p in db.scalars(select(Product)).all()}
    brands = {b.name: b for b in db.scalars(select(Brand)).all()}

    max_date = max((r.review_date for r in reviews), default=date(2026, 11, 28))
    recent_cutoff = max_date - timedelta(days=30)
    prior_cutoff = max_date - timedelta(days=60)

    prod_stats: dict[str, dict[str, Any]] = {}
    for p_id, prod in products.items():
        b_obj = brands.get(prod.brand_name)
        prod_stats[p_id] = {
            "product_id": p_id,
            "product_name": prod.product_name,
            "brand": prod.brand_name,
            "category": prod.category,
            "is_portfolio_brand": b_obj.is_portfolio_brand if b_obj else True,
            "total_reviews": 0,
            "rating_sum": 0,
            "positive_count": 0,
            "negative_count": 0,
            "neutral_count": 0,
            "mixed_count": 0,
            "issue_count": 0,
            "recent_neg": 0,
            "prior_neg": 0,
            "top_issues": defaultdict(int),
        }

    for r in reviews:
        st = prod_stats.get(r.product_id)
        if not st:
            continue
        st["total_reviews"] += 1
        st["rating_sum"] += r.rating
        s_label = r.sentiment.sentiment_label if r.sentiment else "Neutral"
        if s_label == "Positive":
            st["positive_count"] += 1
        elif s_label == "Negative":
            st["negative_count"] += 1
            if r.review_date >= recent_cutoff:
                st["recent_neg"] += 1
            elif r.review_date >= prior_cutoff:
                st["prior_neg"] += 1
        elif s_label == "Mixed":
            st["mixed_count"] += 1
        else:
            st["neutral_count"] += 1

        for t in r.topics:
            if t.is_issue:
                st["issue_count"] += 1
                st["top_issues"][t.topic_name] += 1

    rankings: list[dict[str, Any]] = []
    for p_id, st in prod_stats.items():
        tot = max(1, st["total_reviews"])
        avg_r = round(st["rating_sum"] / tot, 2)
        pos_pct = round((st["positive_count"] / tot) * 100.0, 1)
        neg_pct = round((st["negative_count"] / tot) * 100.0, 1)
        defect_density = round((st["issue_count"] / tot) * 100.0, 1)
        csat_index = round((avg_r / 5.0) * 60.0 + (pos_pct * 0.4) - (neg_pct * 0.25), 1)
        top_issue_list = [
            {"topic_name": k, "count": v}
            for k, v in sorted(st["top_issues"].items(), key=lambda x: x[1], reverse=True)[:3]
        ]
        neg_delta = round(
            ((st["recent_neg"] - max(1, st["prior_neg"])) / max(1, st["prior_neg"])) * 100.0, 1
        )
        rankings.append(
            {
                "product_id": p_id,
                "product_name": st["product_name"],
                "brand": st["brand"],
                "category": st["category"],
                "is_portfolio_brand": st["is_portfolio_brand"],
                "total_reviews": st["total_reviews"],
                "avg_rating": avg_r,
                "positive_pct": pos_pct,
                "negative_pct": neg_pct,
                "issue_density_per_100": defect_density,
                "satisfaction_index": csat_index,
                "negative_trend_delta_pct": neg_delta,
                "top_issues": top_issue_list,
            }
        )

    rankings.sort(key=lambda x: x["satisfaction_index"], reverse=True)

    # Competitor vs Portfolio brand comparison
    brand_rollup: dict[str, dict[str, Any]] = {}
    for item in rankings:
        b = item["brand"]
        br = brand_rollup.setdefault(
            b,
            {
                "brand": b,
                "is_portfolio_brand": item["is_portfolio_brand"],
                "total_reviews": 0,
                "weighted_rating": 0.0,
                "weighted_pos": 0.0,
                "weighted_neg": 0.0,
            },
        )
        br["total_reviews"] += item["total_reviews"]
        br["weighted_rating"] += item["avg_rating"] * item["total_reviews"]
        br["weighted_pos"] += item["positive_pct"] * item["total_reviews"]
        br["weighted_neg"] += item["negative_pct"] * item["total_reviews"]

    competitor_comparison = []
    for b, br in brand_rollup.items():
        tot = max(1, br["total_reviews"])
        competitor_comparison.append(
            {
                "brand": b,
                "segment_role": "Portfolio Brand (Synthetic)" if br["is_portfolio_brand"] else "Competitor Benchmark (Synthetic)",
                "is_portfolio_brand": br["is_portfolio_brand"],
                "total_reviews": br["total_reviews"],
                "avg_rating": round(br["weighted_rating"] / tot, 2),
                "positive_pct": round(br["weighted_pos"] / tot, 1),
                "negative_pct": round(br["weighted_neg"] / tot, 1),
            }
        )

    return {
        "product_satisfaction_ranking": rankings,
        "competitor_comparisons": competitor_comparison,
    }
