"""
LLM service — turns a trend + brand profile into interpretation, content
opportunities, and finished content packages.

Design principle for this whole file: the LLM INTERPRETS, it does not
invent facts about the trend itself (that's TrendProvider's job, and
Trend.summary is kept separate from anything written here) and it does not
set the numeric relevance scores (that's scoring.py's job — see the note
there on why those stay deterministic).

Every public function here degrades gracefully: if ANTHROPIC_API_KEY is not
set, or the API call fails for any reason, a clearly-labeled deterministic
template fills in instead (`ai_generated=False` on the result) so the app
never breaks a live demo for lack of a key or a flaky network.
"""
import json
import os
import re
from typing import Any, Optional

from . import scoring

_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5")
_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()

_client = None
if _API_KEY:
    try:
        import anthropic
        _client = anthropic.Anthropic(api_key=_API_KEY)
    except ImportError:
        _client = None


def llm_available() -> bool:
    return _client is not None


def _extract_json(text: str) -> Optional[Any]:
    """LLMs occasionally wrap JSON in prose or code fences despite
    instructions — strip those defensively before parsing."""
    text = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        # last resort: grab the widest {...} or [...] span
        for open_c, close_c in (("{", "}"), ("[", "]")):
            start = text.find(open_c)
            end = text.rfind(close_c)
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(text[start:end + 1])
                except json.JSONDecodeError:
                    continue
    return None


def _call_llm_json(system_prompt: str, user_prompt: str, max_tokens: int = 1400) -> Optional[Any]:
    if not _client:
        return None
    try:
        response = _client.messages.create(
            model=_MODEL,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        text = "".join(block.text for block in response.content if getattr(block, "type", None) == "text")
        return _extract_json(text)
    except Exception:  # noqa: BLE001 — resilience boundary, any failure -> fallback path
        return None


# ============================================================ 1 & 2 & 3 ==
# Trend understanding + brand-trend relevance analysis.
# (Opportunity *scoring* itself is deterministic — see scoring.py — the LLM
# only supplies the qualitative interpretation and a grounded explanation.)

_ANALYSIS_SYSTEM_PROMPT = """You are a senior social + cultural trends analyst working inside a \
marketing tool. You are given a trending word/phrase (with factual metadata already retrieved \
from a trend data source) and a brand profile. Your job is to INTERPRET the trend for this \
brand — never invent facts about the trend that weren't given to you, and never claim a specific \
statistic, study, or number unless it was provided to you.

Respond with ONLY a JSON object (no prose, no markdown fences) with exactly these keys:
{
  "meaning": "1-2 sentences: what the trend actually means/refers to",
  "why_trending": "1-2 sentences: why it's gaining attention right now",
  "usage_patterns": "1-2 sentences: how people are actually using/expressing it online",
  "relevant_audience": "1 sentence: who is driving/engaging with this trend",
  "brand_applications": ["2-4 short bullet-style strings: concrete ways THIS brand could use it"],
  "risks": ["1-3 short bullet-style strings: real risks of this brand using this trend, e.g. feeling forced, short shelf life, tone mismatch, being late to the trend"],
  "is_suitable": true or false,
  "explanation": "1-2 sentences, written for a marketer, explaining the fit for this brand specifically. Ground it in the relevance scores you were given rather than inventing new numbers."
}"""


def analyze_trend(*, trend, brand) -> dict:
    """Returns a dict matching the TrendAnalysis fields (minus ids), always
    including the deterministic scores from scoring.py plus either
    LLM-authored or template-authored qualitative fields."""

    score_result = scoring.compute_scores(
        trend_name=trend.name,
        trend_category=trend.category,
        trend_momentum=trend.momentum,
        trend_keywords=trend.keywords_list(),
        brand_name=brand.name,
        brand_industry=brand.industry,
        brand_products=brand.products,
        brand_target_audience=brand.target_audience,
        brand_platforms=brand.platforms_list(),
    )

    user_prompt = json.dumps({
        "trend": {
            "name": trend.name,
            "category": trend.category,
            "status": trend.status,
            "momentum": trend.momentum,
            "summary_from_trend_source": trend.summary,
            "keywords": trend.keywords_list(),
        },
        "brand": {
            "name": brand.name,
            "industry": brand.industry,
            "products": brand.products,
            "target_audience": brand.target_audience,
            "location": brand.location,
            "platforms": brand.platforms_list(),
            "tone": brand.tone,
            "description": brand.description,
        },
        "computed_relevance_scores": {
            "brand_relevance": score_result.brand_relevance,
            "audience_relevance": score_result.audience_relevance,
            "content_potential": score_result.content_potential,
            "trend_momentum": score_result.trend_momentum_score,
            "overall_opportunity_score": score_result.overall_score,
        },
    }, indent=2)

    llm_result = _call_llm_json(_ANALYSIS_SYSTEM_PROMPT, user_prompt)

    if llm_result and all(k in llm_result for k in
                           ("meaning", "why_trending", "usage_patterns", "relevant_audience",
                            "brand_applications", "risks", "is_suitable")):
        return {
            "meaning": llm_result["meaning"],
            "why_trending": llm_result["why_trending"],
            "usage_patterns": llm_result["usage_patterns"],
            "relevant_audience": llm_result["relevant_audience"],
            "brand_applications": llm_result["brand_applications"],
            "risks": llm_result["risks"],
            "is_suitable": bool(llm_result["is_suitable"]),
            "brand_relevance": score_result.brand_relevance,
            "audience_relevance": score_result.audience_relevance,
            "content_potential": score_result.content_potential,
            "trend_momentum_score": score_result.trend_momentum_score,
            "overall_score": score_result.overall_score,
            "score_explanation": llm_result.get("explanation") or score_result.explanation,
            "ai_generated": True,
        }

    return _fallback_analysis(trend, brand, score_result)


def _fallback_analysis(trend, brand, score_result) -> dict:
    is_suitable = score_result.overall_score >= 55
    return {
        "meaning": (
            f"\"{trend.name}\" is a {trend.category.lower()} trend. Retrieved summary: {trend.summary}"
        ),
        "why_trending": (
            f"It currently has {trend.status.lower()} momentum ({trend.momentum}/100) according to {trend.source}."
        ),
        "usage_patterns": (
            f"Related terms people are pairing it with: {', '.join(trend.keywords_list()) or 'not available'}."
        ),
        "relevant_audience": "Primarily short-form video audiences engaging with culture/lifestyle content.",
        "brand_applications": [
            f"Reframe \"{trend.name}\" around {brand.products or brand.industry}",
            f"Use the trend's format as a hook, then pivot to {brand.name}'s core value proposition",
        ],
        "risks": [
            "Trend may feel forced if the connection to the product isn't made explicit",
            "Short-lived trends can go stale before content goes into production",
        ],
        "is_suitable": is_suitable,
        "brand_relevance": score_result.brand_relevance,
        "audience_relevance": score_result.audience_relevance,
        "content_potential": score_result.content_potential,
        "trend_momentum_score": score_result.trend_momentum_score,
        "overall_score": score_result.overall_score,
        "score_explanation": score_result.explanation,
        "ai_generated": False,
    }


# ==================================================================== 4 ==
# Content idea generation -> a set of ContentOpportunity candidates.

_OPPORTUNITIES_SYSTEM_PROMPT = """You are a senior content strategist. Given a trend analysis and \
a brand profile, propose 4 DISTINCT content opportunities that turn this trend into brand-specific \
content. Vary the platform/format and the angle across the 4 (e.g. one humorous, one educational, \
one relatable/story-driven, one product-focused) so they don't overlap. Only suggest platforms the \
brand actually uses. Do not claim any specific engagement outcome or guarantee results.

Respond with ONLY a JSON array (no prose, no markdown fences) of exactly 4 objects, each with:
{
  "platform": "one of the brand's platforms",
  "format": "e.g. Reel, Carousel, Short Video, Static Post, Story",
  "title": "a punchy, specific content title, similar in spirit to 'A Very Demure Skincare Routine'",
  "angle": "e.g. Humorous + educational / Educational / Relatable / Product-focused",
  "content_idea": "2-3 sentences describing what actually happens in the content",
  "target_audience": "1 short sentence",
  "suggested_timing": "e.g. 'Post within 3-5 days while momentum is rising' — a recommendation, not a guarantee",
  "reason": "1 sentence on why this specific angle fits the trend + brand"
}"""


def generate_content_opportunities(*, trend, brand, analysis: dict) -> list:
    user_prompt = json.dumps({
        "trend": {"name": trend.name, "category": trend.category, "status": trend.status},
        "trend_analysis": {
            "meaning": analysis.get("meaning"),
            "brand_applications": analysis.get("brand_applications"),
            "overall_score": analysis.get("overall_score"),
        },
        "brand": {
            "name": brand.name, "industry": brand.industry, "products": brand.products,
            "target_audience": brand.target_audience, "platforms": brand.platforms_list(),
            "tone": brand.tone,
        },
    }, indent=2)

    llm_result = _call_llm_json(_OPPORTUNITIES_SYSTEM_PROMPT, user_prompt, max_tokens=1600)

    if isinstance(llm_result, list) and llm_result:
        opportunities = []
        for item in llm_result[:4]:
            if not isinstance(item, dict):
                continue
            opportunities.append({
                "platform": item.get("platform") or (brand.platforms_list()[:1] or ["Instagram"])[0],
                "format": item.get("format", "Reel"),
                "title": item.get("title", f"{trend.name} x {brand.name}"),
                "angle": item.get("angle", "Educational"),
                "content_idea": item.get("content_idea", ""),
                "target_audience": item.get("target_audience", brand.target_audience),
                "suggested_timing": item.get("suggested_timing", "Post within the next few days while momentum is rising."),
                "reason": item.get("reason", ""),
                "ai_generated": True,
            })
        if opportunities:
            return opportunities

    return _fallback_opportunities(trend, brand)


_FORMAT_TEMPLATES = [
    {
        "format": "Reel", "angle": "Humorous + educational",
        "title_tpl": "A Very {trend} {noun}",
        "idea_tpl": "Open with the trend's signature phrasing, then show a quick, satisfying {noun_lower} using {products}, landing on a punchline that ties back to \"{trend}.\"",
    },
    {
        "format": "Carousel", "angle": "Educational",
        "title_tpl": "5 Very {trend} {plural_noun}",
        "idea_tpl": "A swipeable carousel breaking down 5 simple, on-brand habits or tips related to {products}, each slide echoing the \"{trend}\" framing.",
    },
    {
        "format": "Short Video", "angle": "Relatable / humorous",
        "title_tpl": "When Your {category_noun} Becomes Very {trend}",
        "idea_tpl": "A relatable before/after or reaction-style clip showing a everyday moment turning \"{trend}\", featuring {brand_name} naturally in the resolution.",
    },
    {
        "format": "Static Post", "angle": "Product-focused",
        "title_tpl": "Products For A Very {trend} {noun}",
        "idea_tpl": "A clean product flatlay or lineup of {products}, captioned to connect directly to the \"{trend}\" moment without overexplaining the meme.",
    },
]


def _fallback_opportunities(trend, brand) -> list:
    platforms = brand.platforms_list() or ["Instagram"]
    products = brand.products or brand.industry
    noun = "Routine" if "skin" in (brand.industry or "").lower() or "beauty" in (brand.industry or "").lower() else "Moment"
    opportunities = []
    for i, tpl in enumerate(_FORMAT_TEMPLATES):
        platform = platforms[i % len(platforms)]
        title = tpl["title_tpl"].format(trend=trend.name, noun=noun, plural_noun=noun.lower() + "s",
                                         category_noun=brand.industry or "routine")
        idea = tpl["idea_tpl"].format(trend=trend.name, noun_lower=noun.lower(), products=products,
                                       brand_name=brand.name)
        opportunities.append({
            "platform": platform,
            "format": tpl["format"],
            "title": title,
            "angle": tpl["angle"],
            "content_idea": idea,
            "target_audience": brand.target_audience or "General brand audience",
            "suggested_timing": (
                "Post within 3-5 days while momentum is rising."
                if trend.status == "Rising" else
                "Post soon — this trend's window is narrowing."
            ),
            "reason": f"Matches the \"{trend.category}\" trend to {brand.name}'s core offering via a {tpl['angle'].lower()} angle.",
            "ai_generated": False,
        })
    return opportunities


# ==================================================================== 5 ==
# Full content package generation for one selected opportunity.

_CONTENT_SYSTEM_PROMPT = """You are a senior social media copywriter. Given one specific content \
opportunity (trend + brand + platform + format + angle), write the complete, ready-to-shoot content \
package. Match the brand's stated tone of voice. Do not invent product claims, prices, or specific \
performance/engagement guarantees. Keep hashtags realistic (mix of broad + niche + branded).

Respond with ONLY a JSON object (no prose, no markdown fences) with exactly these keys:
{
  "hook": "the first 1-2 lines / on-screen text that stops the scroll",
  "main_content": "the core script or body copy — for video formats, write it as short numbered beats; for carousels, write each slide's copy; for static posts, the main visual/copy description",
  "caption": "the actual caption to publish, in the brand's tone",
  "cta": "a single, specific call to action",
  "hashtags": ["6-10 hashtag strings including the # symbol"],
  "visual_direction": "2-3 sentences of concrete shot/styling direction",
  "video_script": "a beat-by-beat script with rough timing IF this is a video format, otherwise an empty string"
}"""


def generate_full_content(*, opportunity, brand, trend) -> dict:
    user_prompt = json.dumps({
        "opportunity": {
            "platform": opportunity.platform, "format": opportunity.format, "title": opportunity.title,
            "angle": opportunity.angle, "content_idea": opportunity.content_idea,
            "target_audience": opportunity.target_audience,
        },
        "trend": {"name": trend.name, "category": trend.category},
        "brand": {
            "name": brand.name, "industry": brand.industry, "products": brand.products,
            "tone": brand.tone, "description": brand.description,
        },
    }, indent=2)

    llm_result = _call_llm_json(_CONTENT_SYSTEM_PROMPT, user_prompt, max_tokens=1600)

    if llm_result and all(k in llm_result for k in
                           ("hook", "main_content", "caption", "cta", "hashtags", "visual_direction")):
        return {
            "hook": llm_result["hook"],
            "main_content": llm_result["main_content"],
            "caption": llm_result["caption"],
            "cta": llm_result["cta"],
            "hashtags": llm_result.get("hashtags") or [],
            "visual_direction": llm_result["visual_direction"],
            "video_script": llm_result.get("video_script") or "",
            "ai_generated": True,
        }

    return _fallback_full_content(opportunity, brand, trend)


def _fallback_full_content(opportunity, brand, trend) -> dict:
    is_video = opportunity.format.lower() in ("reel", "short video", "video", "story")
    hook = f"POV: your {brand.industry.lower()} routine just became very {trend.name.lower()}."
    main_content = (
        f"{opportunity.content_idea}\n\n"
        f"Beat 1 — Open on the \"{trend.name}\" framing.\n"
        f"Beat 2 — Show {brand.products or brand.industry} in use, quick and clean.\n"
        f"Beat 3 — Land on the payoff line and brand mention."
    )
    caption = (
        f"Very {trend.name.lower()}, very {brand.name}. "
        f"Here's how we're keeping our {brand.industry.lower()} routine simple this week. "
        f"{opportunity.reason}"
    )
    cta = f"Save this for your next {brand.industry.lower()} restock and tell us your version in the comments."
    base_tag = "".join(ch for ch in brand.name if ch.isalnum()) or "brand"
    hashtags = [
        f"#{trend.name.replace(' ', '')}",
        f"#{base_tag}",
        f"#{brand.industry.replace(' ', '')}" if brand.industry else "#Marketing",
        "#ContentIdeas",
        f"#{opportunity.platform}Tips",
        "#TrendAlert",
    ]
    visual_direction = (
        f"Natural light, minimal set. Close-up product shots of {brand.products or brand.industry} "
        f"intercut with a talking-head or hands-only demo. Keep pacing snappy to match the trend's tone."
    )
    video_script = main_content if is_video else ""
    return {
        "hook": hook,
        "main_content": main_content,
        "caption": caption,
        "cta": cta,
        "hashtags": hashtags,
        "visual_direction": visual_direction,
        "video_script": video_script,
        "ai_generated": False,
    }
