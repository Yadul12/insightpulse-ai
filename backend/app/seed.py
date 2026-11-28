"""Deterministic Synthetic Dataset Seeder generating 10,250+ Voice of Consumer reviews across Skincare, Personal Care & Beauty."""

from __future__ import annotations

import logging
import os
import random
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, SessionLocal, engine, init_pgvector_extension
from app.models import (
    Brand,
    EvaluationDataset,
    Product,
    PromptVersion,
    Review,
    ReviewEmbedding,
    ReviewImport,
    ReviewSentiment,
    ReviewTopic,
    TopicCategoryDefinition,
)
from app.services.eval_engine import DEFAULT_EVALUATION_CASES, execute_evaluation_suite
from app.services.insights_engine import generate_and_persist_insights
from app.services.nlp_engine import (
    DEFAULT_TOPIC_DEFINITIONS,
    classify_sentiment_baseline,
    compute_content_hash,
    compute_embedding_64d,
    extract_topics_for_review,
    normalize_review_text,
)

logger = logging.getLogger(__name__)
settings = get_settings()

SYNTHETIC_BRANDS: list[dict[str, Any]] = [
    {
        "brand_code": "BRD-LUMINAGLOW",
        "name": "LuminaGlow Botanicals (Synthetic)",
        "market_segment": "Clean Botanical Skincare & Beauty",
        "is_portfolio_brand": True,
        "description": "Synthetic D2C botanical skincare brand focusing on radiance and barrier care.",
    },
    {
        "brand_code": "BRD-HYDRAPURE",
        "name": "HydraPure DermLabs (Synthetic)",
        "market_segment": "Clinical Active Dermocosmetics",
        "is_portfolio_brand": True,
        "description": "Synthetic clinical-grade active formulation brand for targeted skin concerns.",
    },
    {
        "brand_code": "BRD-VERDANTROOTS",
        "name": "VerdantRoots Personal Care (Synthetic)",
        "market_segment": "Natural Hair & Body Care",
        "is_portfolio_brand": True,
        "description": "Synthetic personal care brand specializing in scalp, hair fall, and body hydration.",
    },
    {
        "brand_code": "BRD-AURAVEDA-COMP",
        "name": "AuraVeda Benchmarks (Synthetic Competitor)",
        "market_segment": "Competitor Market Benchmark",
        "is_portfolio_brand": False,
        "description": "Synthetic competitor benchmark brand used for comparative market intelligence.",
    },
]

SYNTHETIC_PRODUCTS: list[dict[str, Any]] = [
    {
        "product_id": "PRD-SKIN-001",
        "product_name": "LuminaGlow 15% Vitamin C Face Serum",
        "brand_name": "LuminaGlow Botanicals (Synthetic)",
        "category": "Skincare",
        "sub_category": "Face Serum",
        "mrp_price": 599.0,
        "packaging_type": "Airless Pump Bottle 30ml",
        "key_ingredients": "15% L-Ascorbic Acid, Ferulic Acid, Kakadu Plum",
        "profile": "pump_issue_and_glow",
    },
    {
        "product_id": "PRD-SKIN-002",
        "product_name": "HydraPure 10% Niacinamide Gel Moisturizer",
        "brand_name": "HydraPure DermLabs (Synthetic)",
        "category": "Skincare",
        "sub_category": "Moisturizer",
        "mrp_price": 499.0,
        "packaging_type": "Frosted Glass Jar 50g",
        "key_ingredients": "10% Niacinamide, Zinc PCA, Hyaluronic Acid",
        "profile": "high_satisfaction_hero",
    },
    {
        "product_id": "PRD-SKIN-003",
        "product_name": "LuminaGlow Rice Water & Ceramide Foaming Cleanser",
        "brand_name": "LuminaGlow Botanicals (Synthetic)",
        "category": "Skincare",
        "sub_category": "Face Wash",
        "mrp_price": 349.0,
        "packaging_type": "Foaming Pump 150ml",
        "key_ingredients": "Fermented Rice Water, 5X Ceramides, Glycerin",
        "profile": "leakage_and_gentle",
    },
    {
        "product_id": "PRD-SUN-004",
        "product_name": "HydraPure Ultra-Matte SPF 50 PA++++ Sunscreen Gel",
        "brand_name": "HydraPure DermLabs (Synthetic)",
        "category": "Sun Care",
        "sub_category": "Sunscreen",
        "mrp_price": 549.0,
        "packaging_type": "Squeeze Tube 50g",
        "key_ingredients": "Tinosorb S, Uvinul A Plus, Niacinamide, Silica",
        "profile": "texture_and_uv",
    },
    {
        "product_id": "PRD-HAIR-005",
        "product_name": "VerdantRoots Red Onion & Rosemary Hair Fall Control Shampoo",
        "brand_name": "VerdantRoots Personal Care (Synthetic)",
        "category": "Hair Care",
        "sub_category": "Shampoo",
        "mrp_price": 399.0,
        "packaging_type": "Flip-Top Bottle 250ml",
        "key_ingredients": "Red Onion Seed Extract, Rosemary Oil, Plant Keratin",
        "profile": "leakage_and_fragrance",
    },
    {
        "product_id": "PRD-HAIR-006",
        "product_name": "VerdantRoots Argan & Peptide Frizz-Taming Hair Mask",
        "brand_name": "VerdantRoots Personal Care (Synthetic)",
        "category": "Hair Care",
        "sub_category": "Hair Mask",
        "mrp_price": 499.0,
        "packaging_type": "Wide-Mouth Tub 200g",
        "key_ingredients": "Moroccan Argan Oil, Pea Peptides, Shea Butter",
        "profile": "high_satisfaction_hero",
    },
    {
        "product_id": "PRD-BODY-007",
        "product_name": "VerdantRoots Shea & Oat Barrier Repair Body Lotion",
        "brand_name": "VerdantRoots Personal Care (Synthetic)",
        "category": "Body Care",
        "sub_category": "Body Lotion",
        "mrp_price": 429.0,
        "packaging_type": "Dispenser Pump 300ml",
        "key_ingredients": "Colloidal Oatmeal, Raw Shea Butter, Panthenol",
        "profile": "pump_issue_and_hydration",
    },
    {
        "product_id": "PRD-SKIN-008",
        "product_name": "HydraPure 2% Salicylic Acid BHA Clarifying Toner",
        "brand_name": "HydraPure DermLabs (Synthetic)",
        "category": "Skincare",
        "sub_category": "Toner",
        "mrp_price": 449.0,
        "packaging_type": "Dropper Bottle 100ml",
        "key_ingredients": "2% Salicylic Acid, Green Tea, Allantoin",
        "profile": "irritation_and_acne",
    },
    {
        "product_id": "PRD-BEAUTY-009",
        "product_name": "LuminaGlow Hyaluronic Tinted Lip & Cheek Serum Balm",
        "brand_name": "LuminaGlow Botanicals (Synthetic)",
        "category": "Beauty & Color",
        "sub_category": "Lip & Cheek Tint",
        "mrp_price": 329.0,
        "packaging_type": "Applicator Tube 10ml",
        "key_ingredients": "Hyaluronic Filling Spheres, Vitamin E, Berry Pigments",
        "profile": "pricing_and_color",
    },
    {
        "product_id": "PRD-BODY-010",
        "product_name": "LuminaGlow Tea Tree & Mint Clarifying Body Wash",
        "brand_name": "LuminaGlow Botanicals (Synthetic)",
        "category": "Personal Care",
        "sub_category": "Body Wash",
        "mrp_price": 299.0,
        "packaging_type": "Flip-Cap Bottle 250ml",
        "key_ingredients": "Australian Tea Tree Oil, Peppermint, Aloe Vera",
        "profile": "delivery_and_freshness",
    },
    {
        "product_id": "PRD-COMP-011",
        "product_name": "AuraVeda C-Bright 15% Vitamin Serum (Competitor)",
        "brand_name": "AuraVeda Benchmarks (Synthetic Competitor)",
        "category": "Skincare",
        "sub_category": "Face Serum",
        "mrp_price": 649.0,
        "packaging_type": "Glass Dropper 30ml",
        "key_ingredients": "Ethyl Ascorbic Acid, Citrus Extract",
        "profile": "competitor_mixed",
    },
    {
        "product_id": "PRD-COMP-012",
        "product_name": "AuraVeda HydraShield SPF 50 Fluid (Competitor)",
        "brand_name": "AuraVeda Benchmarks (Synthetic Competitor)",
        "category": "Sun Care",
        "sub_category": "Sunscreen",
        "mrp_price": 599.0,
        "packaging_type": "Pump Tube 50g",
        "key_ingredients": "Avobenzone, Octocrylene, Aloe",
        "profile": "competitor_mixed",
    },
]

PLATFORMS = [
    "Direct Brand Webstore",
    "Amazon Marketplace",
    "Nykaa Beauty Marketplace",
    "Flipkart Commerce",
    "QuickCommerce Blink",
]

# Archetype templates with rich domain vocabulary and realistic customer phrasing
ARCHETYPES: list[dict[str, Any]] = [
    # Positive templates
    {
        "weight_by_profile": {
            "high_satisfaction_hero": 35,
            "pump_issue_and_glow": 22,
            "texture_and_uv": 24,
            "leakage_and_gentle": 26,
            "default": 24,
        },
        "ratings": [5, 5, 4],
        "templates": [
            "Absolutely love {product}! The lightweight texture absorbs quickly into my skin with zero sticky or greasy feel, and I noticed a visible glow and brighter complexion within three weeks.",
            "Very effective formula on {product}. My skin feels deeply hydrated and smoother, the ingredients like {ingredient} work well without any irritation on my sensitive skin.",
            "Great results from {product}! Packaging arrived intact with fast delivery, the subtle scent is pleasant, and the consistency layers beautifully under my daily routine. Worth every penny.",
            "This is my third repurchase of {product}. Works well for daily personal care, visibly improved hydration and clarity, and the price is very affordable for the quality.",
            "Fantastic product effectiveness! {product} delivered clearer skin and smooth texture within a month. No breakouts, no white cast, and sturdy bottle packaging.",
        ],
    },
    # Packaging quality issue templates
    {
        "weight_by_profile": {
            "pump_issue_and_glow": 28,
            "pump_issue_and_hydration": 26,
            "default": 7,
        },
        "ratings": [1, 2, 2, 3],
        "templates": [
            "Very disappointed with the packaging quality of {product}. The pump stopped working after just ten days of use and the dispenser nozzle is completely jammed so I have to unscrew the cap every morning.",
            "The serum inside {product} is decent, however the defective pump bottle broke within the first week. The flimsy plastic cap cracked and the stuck pump refuses to dispense any product.",
            "Terrible container design on {product}. Halfway through the bottle the pump stopped pumping and is hard to press. Please fix this broken pump dispenser hardware!",
            "Good formulation but horrible packaging on {product}. The nozzle jammed on day 4 and the cap broke in my travel bag. Packaging quality needs urgent improvement.",
        ],
    },
    # Product leakage issue templates
    {
        "weight_by_profile": {
            "leakage_and_gentle": 25,
            "leakage_and_fragrance": 26,
            "delivery_and_freshness": 18,
            "default": 7,
        },
        "ratings": [1, 1, 2],
        "templates": [
            "My order of {product} arrived with a broken seal and liquid leaked all over the inside of the cardboard parcel. Nearly a third of the bottle was spilled before I even opened it.",
            "Serious product leakage issue with {product}! The cap was unsealed during transit and the product oozed out, leaving a messy parcel and a half empty container.",
            "Received {product} leaking badly from the neck thread. There was no inner foil seal under the flip cap so liquid spilled throughout shipping. Waste of money.",
        ],
    },
    # Skin irritation issue templates
    {
        "weight_by_profile": {
            "irritation_and_acne": 26,
            "pump_issue_and_glow": 14,
            "competitor_mixed": 15,
            "default": 5,
        },
        "ratings": [1, 1, 2],
        "templates": [
            "Do not recommend {product} for sensitive skin. Within two days of applying it I experienced severe skin irritation, redness on my cheeks, and a burning sensation.",
            "{product} broke me out with tiny bumps and itching around my jawline. The harsh formula caused stinging and acne breakouts right after the second application.",
            "Experienced an allergic rash and redness after patch testing {product}. The active ingredients felt too harsh and left my skin barrier irritated and peeling.",
        ],
    },
    # Texture & consistency issue templates
    {
        "weight_by_profile": {
            "texture_and_uv": 24,
            "competitor_mixed": 18,
            "default": 6,
        },
        "ratings": [2, 2, 3],
        "templates": [
            "Disappointed by the texture of {product}. It feels heavy and sticky on skin, leaves a noticeable white cast on medium skin tones, and pills under makeup.",
            "The consistency of {product} is far too greasy and leaves an oily residue in humid weather. Also experienced bad pilling whenever I layered it over moisturizer.",
            "Not happy with the absorption of {product}. The texture is clumpy and sticky rather than lightweight, taking forever to sink in.",
        ],
    },
    # Product fragrance issue templates
    {
        "weight_by_profile": {
            "leakage_and_fragrance": 20,
            "delivery_and_freshness": 16,
            "competitor_mixed": 14,
            "default": 6,
        },
        "ratings": [2, 2, 3],
        "templates": [
            "The overpowering smell of {product} gave me an instant headache. It has a strong artificial scent and chemical smell that lingers for hours—wish it were fragrance-free.",
            "Cannot tolerate the pungent fragrance in {product}. The perfume is way too strong for a facial or personal care product and smells synthetic.",
        ],
    },
    # Product effectiveness / no results templates
    {
        "weight_by_profile": {
            "competitor_mixed": 20,
            "default": 7,
        },
        "ratings": [1, 2, 2],
        "templates": [
            "Used {product} consistently for six weeks and saw zero results. It made no difference to my dark spots or hydration—completely ineffective and a waste of money.",
            "Very disappointing effectiveness from {product}. It did nothing for my hair fall or skin texture despite finishing the entire bottle. No improvement at all.",
        ],
    },
    # Pricing & value issue templates
    {
        "weight_by_profile": {
            "pricing_and_color": 28,
            "default": 6,
        },
        "ratings": [2, 3, 3],
        "templates": [
            "{product} works okay, but it is overpriced for such a tiny bottle. Very little quantity for the high price tag—not worth the cost compared to alternatives.",
            "The recent price hike on {product} makes it too expensive for regular monthly use. Good quality ingredients, however the small portion size lowers value for money.",
        ],
    },
    # Delivery experience issue templates
    {
        "weight_by_profile": {
            "delivery_and_freshness": 22,
            "default": 6,
        },
        "ratings": [1, 2, 3],
        "templates": [
            "Frustrated with the delivery experience for {product}. The shipment experienced delayed delivery by eight days and arrived in a crushed box with a damaged parcel exterior.",
            "Slow shipping and poor courier handling on my {product} order. The outer box looked tampered and arrived late after multiple follow-ups.",
        ],
    },
    # Mixed / Nuanced contrast templates (including rating-sentiment discrepancy cases!)
    {
        "weight_by_profile": {
            "default": 10,
        },
        "ratings": [3, 4, 4, 2],
        "templates": [
            "I really love how effective {product} is for glowing skin and hydration, but the pump stopped working halfway and the price is slightly expensive.",
            "Giving 4 stars because {product} gives amazing results on skin texture, however the bottle leaked slightly during delivery and the fragrance is a bit strong.",
            "Neutral experience with {product}. Packaging and delivery were fine and texture is okay, though results are gradual so far after two weeks of routine use.",
            "4 stars overall for {product}, but honestly I am disappointed that the defective pump jammed on week two and caused a messy spill on my shelf.",
        ],
    },
]

DETAIL_SUFFIXES = [
    "Batch verified purchase from my monthly skincare replenishment.",
    "Tested in humid coastal weather across morning and evening routines.",
    "Compared this directly against two other D2C personal care formulas this quarter.",
    "Sharing honest feedback after 21 days of daily application.",
    "Customer support acknowledged my batch feedback ticket promptly.",
    "Used alongside a gentle ceramide routine during the autumn season.",
    "Applied twice daily as instructed on the outer carton label.",
    "Purchased during the monthly marketplace beauty sale event.",
    "Checked ingredient list carefully before ordering for my household.",
    "Will monitor how the remainder of the bottle performs over the next fortnight.",
]


def seed_database_if_needed(db: Session, force: bool = False) -> dict[str, Any]:
    """Deterministically seed brands, products, 10,250+ reviews, sentiments, topics, embeddings, prompts, insights, and eval runs."""
    init_pgvector_extension()
    Base.metadata.create_all(bind=engine)

    existing_count = db.scalar(select(func.count(Review.id))) or 0
    target_count = max(10000, settings.SYNTHETIC_REVIEW_COUNT)

    if existing_count >= target_count and not force:
        logger.info("Database already contains %d reviews (>= %d); skipping re-seed.", existing_count, target_count)
        return {"seeded": False, "existing_reviews": existing_count}

    logger.info("Seeding InsightPulse AI synthetic corpus (%d reviews, seed=%d)...", target_count, settings.SYNTHETIC_SEED)
    rng = random.Random(settings.SYNTHETIC_SEED)

    # 1. Seed Topic Category Definitions
    existing_tdefs = {t.topic_code for t in db.scalars(select(TopicCategoryDefinition)).all()}
    for tdef in DEFAULT_TOPIC_DEFINITIONS:
        if tdef["topic_code"] not in existing_tdefs:
            db.add(
                TopicCategoryDefinition(
                    topic_code=tdef["topic_code"],
                    topic_name=tdef["topic_name"],
                    category_group=tdef["category_group"],
                    description=tdef["description"],
                    aliases=tdef["aliases"],
                    issue_keywords=tdef["issue_keywords"],
                    is_active=True,
                )
            )
    db.flush()

    # 2. Seed Prompt Versions
    prompts_data = [
        {
            "version_tag": "v1.0-grounded-strict",
            "name": "Grounded Evidence Strict Citation (Default)",
            "task_type": "rag_copilot",
            "temperature": 0.0,
            "is_active": True,
            "description": "Strict zero-hallucination RAG prompt requiring inline [REV-XXXXX] citations and automatic abstention when evidence is insufficient.",
            "system_prompt": (
                "You are InsightPulse AI, an enterprise Voice of Consumer intelligence analyst. "
                "STRICT RULES:\n"
                "1. Never invent or extrapolate customer feedback beyond the provided review records.\n"
                "2. Cite exact review IDs in brackets [REV-XXXXX] for every finding and factual claim.\n"
                "3. If retrieved evidence is insufficient to answer the question, explicitly declare INSUFFICIENT EVIDENCE.\n"
                "4. Maintain strict separation between Observed Facts and Suggested Business Actions."
            ),
            "user_template": "Consumer Question: {{query}}\nActive Filters: {{filters}}\nRetrieved Evidence:\n{{evidence}}",
        },
        {
            "version_tag": "v1.1-executive-concise",
            "name": "Executive Brief Concise Synthesis",
            "task_type": "rag_copilot",
            "temperature": 0.1,
            "is_active": False,
            "description": "Concise C-suite summary prioritizing top-3 defect clusters and immediate operational remediation steps with citations.",
            "system_prompt": (
                "You are an executive consumer insights advisor. Summarize retrieved review evidence concisely into "
                "bulleted operational takeaways with verified [REV-XXXXX] citations. Never fabricate claims."
            ),
            "user_template": "Executive Query: {{query}}\nEvidence Records:\n{{evidence}}",
        },
        {
            "version_tag": "v1.2-root-cause-analytic",
            "name": "Quality Engineering & Packaging RCA Prompt",
            "task_type": "rag_copilot",
            "temperature": 0.0,
            "is_active": False,
            "description": "Specialized root-cause prompt focusing on packaging mechanics, formulation tolerance, and batch-level defect isolation.",
            "system_prompt": (
                "You are a Quality Assurance & R&D Formulation Analyst. Examine retrieved customer reviews to isolate "
                "mechanical packaging failures, transit leakage, and dermal tolerance signals. Cite [REV-XXXXX] for every claim."
            ),
            "user_template": "QA Investigation Query: {{query}}\nEvidence Corpus:\n{{evidence}}",
        },
    ]
    existing_prompts = {p.version_tag for p in db.scalars(select(PromptVersion)).all()}
    for p_item in prompts_data:
        if p_item["version_tag"] not in existing_prompts:
            db.add(PromptVersion(**p_item))
    db.flush()

    # 3. Seed Evaluation Dataset
    existing_eval_ds = db.scalar(
        select(EvaluationDataset).where(EvaluationDataset.dataset_version == "eval-voc-v1.0")
    )
    if not existing_eval_ds:
        db.add(
            EvaluationDataset(
                dataset_version="eval-voc-v1.0",
                name="InsightPulse Golden VoC Benchmark Suite v1.0",
                description=(
                    "Representative consumer intelligence evaluation suite covering product root-cause analysis, "
                    "packaging/leakage detection, multi-product comparison, positive attribute extraction, and "
                    "adversarial unsupported-claim guardrails."
                ),
                cases=DEFAULT_EVALUATION_CASES,
            )
        )
    db.flush()

    # 4. Seed Brands & Products
    brand_map: dict[str, int] = {}
    for b_data in SYNTHETIC_BRANDS:
        b_obj = db.scalar(select(Brand).where(Brand.name == b_data["name"]))
        if not b_obj:
            b_obj = Brand(**b_data)
            db.add(b_obj)
            db.flush()
        brand_map[b_data["name"]] = b_obj.id

    existing_prods = {p.product_id for p in db.scalars(select(Product)).all()}
    for p_data in SYNTHETIC_PRODUCTS:
        if p_data["product_id"] not in existing_prods:
            db.add(
                Product(
                    product_id=p_data["product_id"],
                    product_name=p_data["product_name"],
                    brand_id=brand_map[p_data["brand_name"]],
                    brand_name=p_data["brand_name"],
                    category=p_data["category"],
                    sub_category=p_data["sub_category"],
                    mrp_price=p_data["mrp_price"],
                    packaging_type=p_data["packaging_type"],
                    key_ingredients=p_data["key_ingredients"],
                    launch_date=date(2025, 3, 1),
                )
            )
    db.flush()

    # 5. Create seed import history batch record
    seed_batch_id = f"IMP-SEED-{settings.SYNTHETIC_SEED}-10K"
    seed_import = db.scalar(select(ReviewImport).where(ReviewImport.batch_id == seed_batch_id))
    if not seed_import:
        seed_import = ReviewImport(
            batch_id=seed_batch_id,
            filename=f"synthetic_voc_corpus_seed_{settings.SYNTHETIC_SEED}.csv",
            source_type="synthetic_seed",
            status="completed",
            total_records=target_count,
            valid_records=target_count,
            duplicate_records=0,
            rejected_records=0,
            column_mapping={k: k for k in ["review_id", "product_id", "product_name", "brand", "rating", "review_text", "review_date", "platform", "verified_purchase", "helpful_votes", "category", "language"]},
            error_logs=[],
            rejected_csv_content="",
            completed_at=datetime.now(UTC),
        )
        db.add(seed_import)
        db.flush()

    # Pre-compute NLP + Embedding cache on unique base templates per product so 10,250 rows seed in ~3 seconds
    base_nlp_cache: dict[str, dict[str, Any]] = {}
    end_date = date(2026, 11, 25)
    start_index = existing_count + 1
    rows_to_create = target_count - existing_count

    reviews_batch: list[dict[str, Any]] = []
    sentiments_batch: list[dict[str, Any]] = []
    topics_batch: list[dict[str, Any]] = []
    embeddings_batch: list[dict[str, Any]] = []

    now_utc = datetime.now(UTC)

    for i in range(start_index, start_index + rows_to_create):
        review_id = f"REV-{i:05d}"
        prod = rng.choice(SYNTHETIC_PRODUCTS)
        profile = prod["profile"]

        # Select archetype using weighted probabilities for the product profile
        weights = [
            arch["weight_by_profile"].get(profile, arch["weight_by_profile"].get("default", 10))
            for arch in ARCHETYPES
        ]
        chosen_arch = rng.choices(ARCHETYPES, weights=weights, k=1)[0]
        raw_template = rng.choice(chosen_arch["templates"])
        rating = rng.choice(chosen_arch["ratings"])
        ingredient = prod["key_ingredients"].split(",")[0].strip()

        base_sentence = raw_template.format(
            product=prod["product_name"],
            ingredient=ingredient,
        )
        suffix = DETAIL_SUFFIXES[i % len(DETAIL_SUFFIXES)]
        review_text = f"{base_sentence} {suffix} (Batch #{100 + (i % 890)})"
        norm_text = normalize_review_text(review_text)

        # Spread dates across the last 180 days with an uptick in packaging/leakage complaints in the last 30 days
        if "pump" in base_sentence.lower() or "leaked" in base_sentence.lower():
            days_ago = rng.randint(0, 45) if rng.random() < 0.65 else rng.randint(46, 180)
        else:
            days_ago = rng.randint(0, 180)
        rev_date = end_date - timedelta(days=days_ago)

        platform = rng.choices(PLATFORMS, weights=[30, 28, 22, 12, 8], k=1)[0]
        verified = rng.random() < 0.88
        helpful = rng.randint(0, 45) if rating in (1, 5) else rng.randint(0, 12)
        c_hash = compute_content_hash(prod["product_id"], norm_text, rev_date.isoformat())

        cache_key = f"{prod['product_id']}::{base_sentence}::{rating}"
        if cache_key not in base_nlp_cache:
            sent_res = classify_sentiment_baseline(base_sentence, rating)
            extracted_topics = extract_topics_for_review(base_sentence, sent_res["sentiment_label"], rating)
            emb_vec = compute_embedding_64d(f"{prod['product_name']} {prod['category']} {base_sentence}")
            base_nlp_cache[cache_key] = {
                "sentiment": sent_res,
                "topics": extracted_topics,
                "embedding": emb_vec,
            }

        cached = base_nlp_cache[cache_key]
        sent = cached["sentiment"]

        reviews_batch.append(
            {
                "review_id": review_id,
                "import_id": seed_import.id,
                "product_id": prod["product_id"],
                "product_name": prod["product_name"],
                "brand": prod["brand_name"],
                "rating": rating,
                "review_text": review_text,
                "normalized_text": norm_text,
                "content_hash": c_hash,
                "review_date": rev_date,
                "platform": platform,
                "verified_purchase": verified,
                "helpful_votes": helpful,
                "category": prod["category"],
                "language": "en",
                "is_synthetic": True,
                "created_at": now_utc,
            }
        )

        sentiments_batch.append(
            {
                "review_id": review_id,
                "sentiment_label": sent["sentiment_label"],
                "sentiment_score": sent["sentiment_score"],
                "confidence": sent["confidence"],
                "provider": sent["provider"],
                "model_name": sent["model_name"],
                "rating_discrepancy": sent["rating_discrepancy"],
                "reasoning": sent["reasoning"],
                "analyzed_at": now_utc,
            }
        )

        for t_item in cached["topics"]:
            topics_batch.append(
                {
                    "review_id": review_id,
                    "topic_code": t_item["topic_code"],
                    "topic_name": t_item["topic_name"],
                    "category_group": t_item["category_group"],
                    "is_issue": t_item["is_issue"],
                    "matched_keywords": t_item["matched_keywords"],
                    "extracted_phrase": t_item["extracted_phrase"],
                    "relevance_score": t_item["relevance_score"],
                    "topic_sentiment": t_item["topic_sentiment"],
                    "created_at": now_utc,
                }
            )

        embeddings_batch.append(
            {
                "review_id": review_id,
                "provider": "deterministic_semantic_v1",
                "model_name": "voc-embed-64d-v1",
                "dimension": 64,
                "embedding": cached["embedding"],
                "created_at": now_utc,
            }
        )

        if len(reviews_batch) >= 2000:
            db.execute(insert(Review), reviews_batch)
            db.execute(insert(ReviewSentiment), sentiments_batch)
            if topics_batch:
                db.execute(insert(ReviewTopic), topics_batch)
            db.execute(insert(ReviewEmbedding), embeddings_batch)
            db.commit()
            reviews_batch.clear()
            sentiments_batch.clear()
            topics_batch.clear()
            embeddings_batch.clear()

    if reviews_batch:
        db.execute(insert(Review), reviews_batch)
        db.execute(insert(ReviewSentiment), sentiments_batch)
        if topics_batch:
            db.execute(insert(ReviewTopic), topics_batch)
        db.execute(insert(ReviewEmbedding), embeddings_batch)
        db.commit()

    # 6. Generate structured business insights from the seeded corpus
    insights = generate_and_persist_insights(db)

    # 7. Run baseline evaluation benchmarks eagerly on dedicated servers; defer on serverless cold-start
    if not (os.getenv("VERCEL") or os.getenv("VERCEL_SERVERLESS")):
        execute_evaluation_suite(db, "eval-voc-v1.0", "v1.0-grounded-strict", "demo")
        execute_evaluation_suite(db, "eval-voc-v1.0", "v1.1-executive-concise", "demo")

    total_now = db.scalar(select(func.count(Review.id))) or 0
    logger.info("Completed seeding %d synthetic reviews and %d business insights.", total_now, len(insights))
    return {
        "seeded": True,
        "total_reviews": total_now,
        "insights_generated": len(insights),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as session:
        result = seed_database_if_needed(session)
        print("Seed Result:", result)
