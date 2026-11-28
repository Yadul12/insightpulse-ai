"""Customer Sentiment Engine, Topic Extraction, Issue Detection, and 64D Vector Embeddings."""

from __future__ import annotations

import hashlib
import json
import logging
import math
import re
from typing import Any

import httpx
import numpy as np

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

DEFAULT_TOPIC_DEFINITIONS: list[dict[str, Any]] = [
    {
        "topic_code": "packaging_quality",
        "topic_name": "Packaging Quality",
        "category_group": "Packaging & Hardware",
        "description": "Pump dispenser reliability, bottle durability, cap tightness, and nozzle build.",
        "aliases": [
            "pump",
            "bottle",
            "cap",
            "dispenser",
            "packaging",
            "nozzle",
            "container",
            "dropper",
            "tube",
        ],
        "issue_keywords": [
            "pump stopped",
            "broken pump",
            "defective pump",
            "jammed",
            "cracked",
            "flimsy",
            "cap broke",
            "doesn't dispense",
            "hard to press",
            "stuck pump",
        ],
    },
    {
        "topic_code": "product_leakage",
        "topic_name": "Product Leakage",
        "category_group": "Packaging & Hardware",
        "description": "In-transit spills, broken inner seals, cap seepage, and leaking containers.",
        "aliases": [
            "leak",
            "leaking",
            "leaked",
            "spill",
            "spilled",
            "oozing",
            "seepage",
            "unsealed",
            "broken seal",
        ],
        "issue_keywords": [
            "leaked",
            "leaking",
            "spilled",
            "broken seal",
            "unsealed",
            "half empty",
            "oozed",
            "messy parcel",
            "liquid spilled",
        ],
    },
    {
        "topic_code": "product_fragrance",
        "topic_name": "Product Fragrance",
        "category_group": "Sensory & Formulation",
        "description": "Aroma intensity, synthetic vs mild scent perception, and fragrance tolerance.",
        "aliases": [
            "fragrance",
            "smell",
            "scent",
            "aroma",
            "odor",
            "perfume",
            "smells",
            "fragrance-free",
        ],
        "issue_keywords": [
            "overpowering smell",
            "too strong",
            "chemical smell",
            "artificial scent",
            "headache",
            "bad odor",
            "pungent",
            "weird smell",
        ],
    },
    {
        "topic_code": "skin_irritation",
        "topic_name": "Skin Irritation",
        "category_group": "Safety & Tolerance",
        "description": "Adverse dermal reactions including redness, stinging, rashes, or acne breakouts.",
        "aliases": [
            "irritation",
            "rash",
            "redness",
            "burning",
            "breakout",
            "breakouts",
            "acne",
            "itching",
            "stinging",
            "sensitive skin",
            "pimples",
            "allergy",
        ],
        "issue_keywords": [
            "rash",
            "redness",
            "burning",
            "broke me out",
            "breakouts",
            "tiny bumps",
            "itching",
            "stinging",
            "irritated",
            "allergic",
            "pimples",
        ],
    },
    {
        "topic_code": "product_effectiveness",
        "topic_name": "Product Effectiveness",
        "category_group": "Efficacy & Results",
        "description": "Observed efficacy on brightness, hydration, acne reduction, hair strength, and UV protection.",
        "aliases": [
            "effective",
            "effectiveness",
            "results",
            "glow",
            "hydration",
            "brightening",
            "dark spots",
            "hair fall",
            "frizz",
            "works well",
            "visible difference",
            "clearer skin",
        ],
        "issue_keywords": [
            "no difference",
            "did nothing",
            "zero results",
            "ineffective",
            "waste of money",
            "didn't work",
            "no improvement",
            "useless",
        ],
    },
    {
        "topic_code": "texture_absorption",
        "topic_name": "Texture & Consistency",
        "category_group": "Sensory & Formulation",
        "description": "Viscosity, absorption rate, white cast, stickiness, and layering feel.",
        "aliases": [
            "texture",
            "sticky",
            "greasy",
            "lightweight",
            "absorbs",
            "absorption",
            "consistency",
            "white cast",
            "pilling",
            "oily",
            "watery",
            "non-greasy",
        ],
        "issue_keywords": [
            "sticky",
            "greasy",
            "heavy on skin",
            "white cast",
            "pilling",
            "pills under makeup",
            "too watery",
            "oily residue",
            "clumpy",
        ],
    },
    {
        "topic_code": "pricing_value",
        "topic_name": "Pricing & Value",
        "category_group": "Commercial & Value",
        "description": "Price-to-quantity perception, value for money, and repeat purchase affordability.",
        "aliases": [
            "price",
            "pricing",
            "cost",
            "value",
            "expensive",
            "overpriced",
            "affordable",
            "worth",
            "quantity",
            "size",
        ],
        "issue_keywords": [
            "overpriced",
            "too expensive",
            "not worth",
            "tiny bottle",
            "very little quantity",
            "price hike",
            "costly",
        ],
    },
    {
        "topic_code": "delivery_experience",
        "topic_name": "Delivery Experience",
        "category_group": "Fulfillment & Logistics",
        "description": "Shipping speed, outer carton condition, fulfillment accuracy, and courier handling.",
        "aliases": [
            "delivery",
            "shipping",
            "courier",
            "arrived",
            "late",
            "delayed",
            "parcel",
            "outer box",
            "dispatch",
        ],
        "issue_keywords": [
            "delayed delivery",
            "arrived late",
            "crushed box",
            "damaged parcel",
            "slow shipping",
            "wrong item",
            "tampered box",
        ],
    },
    {
        "topic_code": "ingredient_preferences",
        "topic_name": "Ingredient Preferences",
        "category_group": "Sensory & Formulation",
        "description": "Active concentration transparency, clean formulation, and specific ingredient feedback.",
        "aliases": [
            "ingredients",
            "niacinamide",
            "vitamin c",
            "hyaluronic",
            "ceramides",
            "salicylic",
            "retinol",
            "paraben-free",
            "sulfate-free",
            "formula",
            "peptides",
        ],
        "issue_keywords": [
            "harsh chemicals",
            "drying alcohol",
            "changed formula",
            "reformulated",
            "oxidized",
            "turned yellow",
            "low concentration",
        ],
    },
]

POSITIVE_CUES = {
    "love",
    "loved",
    "great",
    "excellent",
    "amazing",
    "effective",
    "gentle",
    "lightweight",
    "hydrating",
    "glowing",
    "glow",
    "smooth",
    "absorbs quickly",
    "non-greasy",
    "no white cast",
    "worth every penny",
    "affordable",
    "fast delivery",
    "intact",
    "sturdy",
    "soothing",
    "clearer",
    "soft",
    "repurchase",
    "recommend",
    "fantastic",
    "good",
    "best",
    "pleasant",
    "subtle scent",
    "works well",
}

NEGATIVE_CUES = {
    "disappointed",
    "terrible",
    "worst",
    "waste",
    "leaked",
    "leaking",
    "spilled",
    "broken",
    "stopped working",
    "jammed",
    "rash",
    "redness",
    "burning",
    "breakout",
    "breakouts",
    "itching",
    "stinging",
    "overpowering",
    "headache",
    "sticky",
    "greasy",
    "white cast",
    "pilling",
    "overpriced",
    "expensive",
    "did nothing",
    "no difference",
    "ineffective",
    "late",
    "delayed",
    "crushed",
    "oxidized",
    "chemical smell",
    "defective",
    "poor",
    "horrible",
    "useless",
}

CONTRAST_MARKERS = {"but", "however", "although", "though", "yet", "except", "while"}

SAFE_NEGATED_PHRASES = {
    "no irritation": 0.45,
    "no breakouts": 0.45,
    "no white cast": 0.5,
    "no leakage": 0.4,
    "not sticky": 0.45,
    "not greasy": 0.45,
    "not overpowering": 0.35,
    "never irritated": 0.45,
}


def normalize_review_text(text: str) -> str:
    """Clean and normalize review text while preserving semantic punctuation."""
    if not text:
        return ""
    cleaned = re.sub(r"\s+", " ", text.strip())
    return cleaned


def compute_content_hash(product_id: str, review_text: str, review_date_str: str) -> str:
    """Deterministic SHA-256 content hash for duplicate detection."""
    norm = f"{product_id.strip().upper()}::{normalize_review_text(review_text).lower()}::{review_date_str.strip()}"
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:32]


def classify_sentiment_baseline(review_text: str, rating: int | None = None) -> dict[str, Any]:
    """Explainable heuristic baseline sentiment classifier (never masquerades as LLM)."""
    norm_lower = normalize_review_text(review_text).lower()
    pos_matches: list[str] = []
    neg_matches: list[str] = []

    score = 0.0
    for phrase, boost in SAFE_NEGATED_PHRASES.items():
        if phrase in norm_lower:
            score += boost
            pos_matches.append(phrase)

    for cue in POSITIVE_CUES:
        if cue in norm_lower and f"not {cue}" not in norm_lower and f"no {cue}" not in norm_lower:
            score += 0.35
            pos_matches.append(cue)

    for cue in NEGATIVE_CUES:
        if f"no {cue}" in norm_lower or f"not {cue}" in norm_lower or f"without {cue}" in norm_lower:
            continue
        if cue in norm_lower:
            score -= 0.42
            neg_matches.append(cue)

    has_contrast = any(f" {m} " in f" {norm_lower} " for m in CONTRAST_MARKERS)

    # Incorporate rating weak prior only if text signal is ambiguous
    if rating is not None:
        if abs(score) < 0.2:
            score += (rating - 3.0) * 0.22

    clamped_score = max(-1.0, min(1.0, round(score, 3)))

    # Determine label
    if pos_matches and neg_matches and (has_contrast or abs(clamped_score) <= 0.35):
        label = "Mixed"
        confidence = 0.78
    elif clamped_score >= 0.22:
        label = "Positive"
        confidence = min(0.96, round(0.68 + abs(clamped_score) * 0.28, 3))
    elif clamped_score <= -0.22:
        label = "Negative"
        confidence = min(0.96, round(0.68 + abs(clamped_score) * 0.28, 3))
    else:
        if pos_matches and neg_matches:
            label = "Mixed"
            confidence = 0.74
        else:
            label = "Neutral"
            confidence = 0.72

    rating_discrepancy = False
    if rating is not None:
        if (rating >= 4 and label == "Negative") or (rating <= 2 and label == "Positive"):
            rating_discrepancy = True

    reasoning_parts = []
    if pos_matches:
        reasoning_parts.append(f"Positive signals: {', '.join(sorted(set(pos_matches))[:4])}")
    if neg_matches:
        reasoning_parts.append(f"Negative signals: {', '.join(sorted(set(neg_matches))[:4])}")
    if rating_discrepancy:
        reasoning_parts.append(f"Discrepancy flagged between {rating}-star rating and text polarity")
    if not reasoning_parts:
        reasoning_parts.append("Balanced or factual statement without strong polarity cues")

    return {
        "sentiment_label": label,
        "sentiment_score": clamped_score,
        "confidence": confidence,
        "provider": "heuristic_baseline_v1",
        "model_name": "lexicon-rule-engine-v1",
        "rating_discrepancy": rating_discrepancy,
        "reasoning": "; ".join(reasoning_parts),
    }


def classify_sentiment_llm(review_text: str, rating: int | None = None) -> dict[str, Any]:
    """Call OpenAI-compatible API for LLM sentiment classification when enabled, else explicit baseline."""
    if not settings.is_live_llm_configured:
        return classify_sentiment_baseline(review_text, rating)

    headers = {
        "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.OPENAI_CHAT_MODEL,
        "temperature": 0.0,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a consumer review sentiment classifier. Classify the review into "
                    "Positive, Negative, Neutral, or Mixed. Return strict JSON with keys: "
                    "sentiment_label, sentiment_score (-1 to 1), confidence (0 to 1), reasoning."
                ),
            },
            {
                "role": "user",
                "content": f"Rating: {rating}/5\nReview: {review_text}",
            },
        ],
    }
    try:
        with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = client.post(f"{settings.OPENAI_BASE_URL.rstrip('/')}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            parsed = json.loads(data["choices"][0]["message"]["content"])
            label = parsed.get("sentiment_label", "Neutral")
            if label not in {"Positive", "Negative", "Neutral", "Mixed"}:
                label = "Neutral"
            score = float(parsed.get("sentiment_score", 0.0))
            conf = float(parsed.get("confidence", 0.85))
            discrepancy = bool(
                rating is not None
                and ((rating >= 4 and label == "Negative") or (rating <= 2 and label == "Positive"))
            )
            return {
                "sentiment_label": label,
                "sentiment_score": max(-1.0, min(1.0, score)),
                "confidence": max(0.0, min(1.0, conf)),
                "provider": "openai_compatible_llm",
                "model_name": settings.OPENAI_CHAT_MODEL,
                "rating_discrepancy": discrepancy,
                "reasoning": str(parsed.get("reasoning", "Classified via OpenAI-compatible LLM")),
            }
    except Exception as exc:
        logger.warning("LLM sentiment classification failed (%s); falling back to labeled heuristic baseline", exc)
        fallback = classify_sentiment_baseline(review_text, rating)
        fallback["reasoning"] += " [Fallback: LLM endpoint unreachable]"
        return fallback


def extract_topics_for_review(
    review_text: str,
    sentiment_label: str,
    rating: int,
    topic_definitions: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Extract topics, key phrases, issue flags, and semantic relevance from review text."""
    defs = topic_definitions or DEFAULT_TOPIC_DEFINITIONS
    norm_lower = normalize_review_text(review_text).lower()
    extracted: list[dict[str, Any]] = []

    for tdef in defs:
        if not tdef.get("is_active", True):
            continue
        code = tdef["topic_code"]
        name = tdef["topic_name"]
        group = tdef.get("category_group", "Product Quality")
        aliases: list[str] = [a.lower() for a in tdef.get("aliases", [])]
        issue_kws: list[str] = [k.lower() for k in tdef.get("issue_keywords", [])]

        matched_aliases = [a for a in aliases if a in norm_lower]
        matched_issues = [
            k
            for k in issue_kws
            if k in norm_lower and f"no {k}" not in norm_lower and f"not {k}" not in norm_lower
        ]

        if not matched_aliases and not matched_issues:
            continue

        all_matched = list(dict.fromkeys(matched_issues + matched_aliases))
        anchor = all_matched[0]
        idx = norm_lower.find(anchor)
        start = max(0, idx - 32)
        end = min(len(review_text), idx + len(anchor) + 48)
        snippet = review_text[start:end].strip(" .,;-")

        # Determine if this topic mention is an issue
        is_issue = False
        topic_sentiment = "Positive"
        if matched_issues:
            is_issue = True
            topic_sentiment = "Negative"
        elif sentiment_label == "Negative" and rating <= 2:
            # Check if the local window around the alias contains negative cues
            window = norm_lower[max(0, idx - 45) : min(len(norm_lower), idx + 65)]
            if any(neg in window and f"no {neg}" not in window and f"not {neg}" not in window for neg in NEGATIVE_CUES):
                is_issue = True
                topic_sentiment = "Negative"
            else:
                topic_sentiment = "Neutral"
        elif sentiment_label == "Mixed":
            window = norm_lower[max(0, idx - 45) : min(len(norm_lower), idx + 65)]
            if any(neg in window and f"no {neg}" not in window and f"not {neg}" not in window for neg in NEGATIVE_CUES):
                is_issue = True
                topic_sentiment = "Negative"
            elif any(pos in window for pos in POSITIVE_CUES):
                topic_sentiment = "Positive"
            else:
                topic_sentiment = "Neutral"
        elif sentiment_label == "Neutral":
            topic_sentiment = "Neutral"

        relevance = min(0.99, round(0.74 + 0.08 * len(all_matched) + (0.06 if matched_issues else 0.0), 3))

        extracted.append(
            {
                "topic_code": code,
                "topic_name": name,
                "category_group": group,
                "is_issue": is_issue,
                "matched_keywords": all_matched[:6],
                "extracted_phrase": snippet[:240],
                "relevance_score": relevance,
                "topic_sentiment": topic_sentiment,
            }
        )

    return extracted


def compute_embedding_64d(text: str) -> list[float]:
    """Generate a normalized 64-dimensional semantic + lexical vector embedding.

    Dimensions 0..17 encode positive & negative activations across the 9 core VoC topics.
    Dimensions 18..29 encode domain attributes (skincare, haircare, bodycare, sun care,
    packaging hardware, delivery, efficacy, safety, sensory, value, urgency, praise).
    Dimensions 30..63 encode signed character/token n-gram projections for fine lexical recall.
    """
    norm = normalize_review_text(text).lower()
    vec = np.zeros(64, dtype=np.float64)

    for idx, tdef in enumerate(DEFAULT_TOPIC_DEFINITIONS[:9]):
        base_dim = idx * 2
        alias_hits = sum(1 for a in tdef["aliases"] if a.lower() in norm)
        issue_hits = sum(1 for k in tdef["issue_keywords"] if k.lower() in norm)
        vec[base_dim] = min(2.5, alias_hits * 0.75 + issue_hits * 0.5)
        vec[base_dim + 1] = min(2.5, issue_hits * 1.1)

    domain_concepts = [
        ["serum", "niacinamide", "vitamin c", "face", "skin", "acne", "moisturizer", "cleanser"],
        ["shampoo", "hair", "scalp", "conditioner", "frizz", "hair fall", "oil"],
        ["sunscreen", "spf", "uv", "white cast", "sun", "matte"],
        ["body", "lotion", "wash", "butter", "hydration"],
        ["pump", "bottle", "cap", "nozzle", "dispenser", "packaging", "seal"],
        ["leak", "leaked", "leaking", "spilled", "damaged", "crushed"],
        ["smell", "fragrance", "scent", "odor", "perfume", "chemical"],
        ["rash", "redness", "burning", "itching", "breakout", "sensitive", "irritation"],
        ["sticky", "greasy", "texture", "lightweight", "absorbs", "pilling"],
        ["price", "expensive", "overpriced", "worth", "value", "affordable"],
        ["delivery", "shipping", "courier", "late", "delayed", "arrived"],
        ["love", "great", "effective", "glow", "recommend", "best", "works"],
    ]
    for c_idx, kw_list in enumerate(domain_concepts):
        hits = sum(1 for kw in kw_list if kw in norm)
        vec[18 + c_idx] = min(2.0, hits * 0.65)

    # Signed token projection into dimensions 30..63
    tokens = re.findall(r"[a-z0-9]+", norm)
    for tok in tokens:
        if len(tok) < 2:
            continue
        digest = hashlib.md5(tok.encode("utf-8")).digest()
        slot = 30 + (digest[0] % 34)
        sign = 1.0 if (digest[1] % 2 == 0) else -1.0
        vec[slot] += sign * 0.35

    norm_val = float(np.linalg.norm(vec))
    if norm_val > 1e-9:
        vec = vec / norm_val
    else:
        vec[0] = 1.0
    return [round(float(x), 6) for x in vec]


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=False))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a < 1e-9 or norm_b < 1e-9:
        return 0.0
    return max(-1.0, min(1.0, dot / (norm_a * norm_b)))
