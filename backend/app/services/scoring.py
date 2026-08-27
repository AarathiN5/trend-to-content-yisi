"""
Deterministic relevance + opportunity scoring.

This is intentionally NOT random and NOT a black box: every sub-score comes
from an explainable rule, so `score_explanation` can always point at the
specific reason a number came out the way it did. When an LLM is available
(see llm_service.py), it is used to refine `brand_relevance`,
`content_potential` and the explanation with real judgment about the
trend's meaning — but it is given this heuristic result as context and a
floor, and if the LLM call fails for any reason the heuristic score is what
ships.

Weights (documented, not hidden):
    overall = 0.35 * brand_relevance
            + 0.20 * audience_relevance
            + 0.25 * content_potential
            + 0.20 * trend_momentum
"""
from dataclasses import dataclass

# Category -> industries it naturally speaks to, with an affinity weight.
# "Cultural / Social Media" and "Internet Culture" are deliberately broad —
# format/meme trends can be adapted by almost any brand's tone of voice,
# just with a lower baseline than a direct category match.
_CATEGORY_INDUSTRY_AFFINITY = {
    "Cultural / Social Media": {"__default__": 62},
    "Internet Culture": {"__default__": 55},
    "Beauty / Lifestyle": {"skincare": 95, "beauty": 95, "cosmetics": 92, "wellness": 78, "__default__": 45},
    "Fashion / Lifestyle": {"fashion": 95, "apparel": 93, "accessories": 88, "footwear": 85, "__default__": 42},
    "Lifestyle / Food": {"food": 95, "beverage": 92, "restaurant": 90, "grocery": 85, "__default__": 40},
    "Seasonal / Lifestyle": {"skincare": 88, "beauty": 82, "fashion": 75, "__default__": 55},
    "Seasonal / Retail": {"retail": 90, "fashion": 82, "education": 88, "stationery": 92, "__default__": 55},
    "Consumer / Beauty": {"skincare": 90, "beauty": 92, "cosmetics": 88, "__default__": 48},
    "Lifestyle / Sustainability": {"fashion": 80, "beauty": 72, "home": 78, "food": 65, "__default__": 50},
    "Fitness / Wellness": {"fitness": 95, "wellness": 93, "health": 90, "skincare": 60, "__default__": 40},
}

_YOUTH_AUDIENCE_HINTS = ["gen z", "18", "19", "20s", "student", "college", "young", "teen", "24", "25", "30"]
_YOUTH_TREND_CATEGORIES = {
    "Internet Culture", "Cultural / Social Media", "Beauty / Lifestyle",
    "Fashion / Lifestyle", "Consumer / Beauty", "Lifestyle / Sustainability",
}
_VISUAL_FRIENDLY_CATEGORIES = {
    "Beauty / Lifestyle", "Fashion / Lifestyle", "Lifestyle / Food",
    "Seasonal / Lifestyle", "Consumer / Beauty", "Fitness / Wellness",
}
_SHORT_FORM_PLATFORMS = {"instagram", "tiktok", "youtube", "youtube shorts"}


@dataclass
class ScoreResult:
    brand_relevance: int
    audience_relevance: int
    content_potential: int
    trend_momentum_score: int
    overall_score: int
    explanation: str


def _clamp(v, lo=0, hi=100):
    return max(lo, min(hi, int(round(v))))


def _industry_affinity(category: str, industry: str) -> int:
    table = _CATEGORY_INDUSTRY_AFFINITY.get(category, {"__default__": 50})
    industry_key = (industry or "").strip().lower()
    for key, score in table.items():
        if key != "__default__" and key in industry_key:
            return score
    return table.get("__default__", 50)


def _keyword_overlap_bonus(trend_keywords, trend_summary, brand_products, brand_description) -> int:
    brand_text = f"{brand_products} {brand_description}".lower()
    hits = 0
    for kw in trend_keywords:
        if kw.lower() in brand_text:
            hits += 1
    # small bonus, capped, for literal keyword overlap between trend and brand copy
    return min(10, hits * 5)


def _audience_relevance(category: str, brand_target_audience: str, brand_platforms) -> int:
    audience_text = (brand_target_audience or "").lower()
    score = 55  # neutral baseline
    if category in _YOUTH_TREND_CATEGORIES and any(hint in audience_text for hint in _YOUTH_AUDIENCE_HINTS):
        score += 25
    platforms = {p.lower() for p in (brand_platforms or [])}
    if platforms & _SHORT_FORM_PLATFORMS:
        score += 15
    else:
        score -= 10
    return _clamp(score)


def _content_potential(category: str, brand_products: str) -> int:
    score = 60
    if category in _VISUAL_FRIENDLY_CATEGORIES:
        score += 20
    if brand_products and len(brand_products.split(",")) >= 2:
        score += 10  # more products/services = more angles to shoot
    return _clamp(score)


def compute_scores(*, trend_name: str, trend_category: str, trend_momentum: int,
                    trend_keywords, brand_name: str, brand_industry: str,
                    brand_products: str, brand_target_audience: str,
                    brand_platforms) -> ScoreResult:
    affinity = _industry_affinity(trend_category, brand_industry)
    overlap_bonus = _keyword_overlap_bonus(trend_keywords, "", brand_products, "")
    brand_relevance = _clamp(affinity + overlap_bonus)

    audience_relevance = _audience_relevance(trend_category, brand_target_audience, brand_platforms)
    content_potential = _content_potential(trend_category, brand_products)
    trend_momentum_score = _clamp(trend_momentum)

    overall = (
        0.35 * brand_relevance
        + 0.20 * audience_relevance
        + 0.25 * content_potential
        + 0.20 * trend_momentum_score
    )
    overall_score = _clamp(overall)

    explanation = _explain(
        brand_name, brand_industry, trend_name, trend_category,
        brand_relevance, audience_relevance, content_potential, trend_momentum_score,
    )

    return ScoreResult(
        brand_relevance=brand_relevance,
        audience_relevance=audience_relevance,
        content_potential=content_potential,
        trend_momentum_score=trend_momentum_score,
        overall_score=overall_score,
        explanation=explanation,
    )


def _explain(brand_name, brand_industry, trend_name, trend_category,
             brand_relevance, audience_relevance, content_potential, momentum) -> str:
    parts = []
    if brand_relevance >= 80:
        parts.append(f"a strong natural fit between {trend_category.lower()} and a {brand_industry.lower()} brand")
    elif brand_relevance >= 55:
        parts.append(f"a workable, if indirect, connection between {trend_category.lower()} and {brand_industry.lower()}")
    else:
        parts.append(f"a loose connection to {brand_industry.lower()} — this would need a creative stretch")

    if audience_relevance >= 75:
        parts.append("strong overlap with the brand's target audience and platforms")
    elif audience_relevance >= 55:
        parts.append("reasonable audience overlap")
    else:
        parts.append("limited audience overlap based on the stated target audience and platforms")

    if content_potential >= 80:
        parts.append("high potential for visual, product-forward content")
    elif content_potential >= 60:
        parts.append("decent content potential across a few formats")
    else:
        parts.append("narrower content potential — likely works best as a single lightweight format")

    momentum_desc = "still climbing" if momentum >= 70 else ("holding steady" if momentum >= 45 else "cooling off")

    return (
        f"For {brand_name}, \"{trend_name}\" shows {parts[0]}, with {parts[1]} and {parts[2]}. "
        f"Momentum is currently {momentum_desc} ({momentum}/100)."
    )
