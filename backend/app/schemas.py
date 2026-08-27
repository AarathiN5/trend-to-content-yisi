"""Pydantic schemas — request/response contracts for the API."""
import datetime as dt
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------- Brand ----
class BrandCreate(BaseModel):
    name: str
    industry: str
    products: str = ""
    target_audience: str = ""
    location: str = ""
    platforms: List[str] = Field(default_factory=list)
    tone: str = ""
    description: str = ""


class BrandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    industry: str
    products: str
    target_audience: str
    location: str
    platforms: List[str]
    tone: str
    description: str
    created_at: dt.datetime

    @classmethod
    def from_orm_obj(cls, obj):
        return cls(
            id=obj.id, name=obj.name, industry=obj.industry, products=obj.products,
            target_audience=obj.target_audience, location=obj.location,
            platforms=obj.platforms_list(), tone=obj.tone, description=obj.description,
            created_at=obj.created_at,
        )


# ---------------------------------------------------------------- Trend ----
class TrendOut(BaseModel):
    id: int
    name: str
    category: str
    status: str
    momentum: int
    source: str
    summary: str
    keywords: List[str]
    detected_at: dt.datetime

    @classmethod
    def from_orm_obj(cls, obj):
        return cls(
            id=obj.id, name=obj.name, category=obj.category, status=obj.status,
            momentum=obj.momentum, source=obj.source, summary=obj.summary,
            keywords=obj.keywords_list(), detected_at=obj.detected_at,
        )


# ------------------------------------------------------- Trend Analysis ----
class TrendAnalysisOut(BaseModel):
    id: int
    trend_id: int
    brand_id: int
    meaning: str
    why_trending: str
    usage_patterns: str
    relevant_audience: str
    brand_applications: List[str]
    risks: List[str]
    is_suitable: bool
    brand_relevance: int
    audience_relevance: int
    content_potential: int
    trend_momentum_score: int
    overall_score: int
    score_explanation: str
    ai_generated: bool
    created_at: dt.datetime

    @classmethod
    def from_orm_obj(cls, obj):
        return cls(
            id=obj.id, trend_id=obj.trend_id, brand_id=obj.brand_id,
            meaning=obj.meaning, why_trending=obj.why_trending,
            usage_patterns=obj.usage_patterns, relevant_audience=obj.relevant_audience,
            brand_applications=obj.brand_applications_list(), risks=obj.risks_list(),
            is_suitable=obj.is_suitable, brand_relevance=obj.brand_relevance,
            audience_relevance=obj.audience_relevance, content_potential=obj.content_potential,
            trend_momentum_score=obj.trend_momentum_score, overall_score=obj.overall_score,
            score_explanation=obj.score_explanation, ai_generated=obj.ai_generated,
            created_at=obj.created_at,
        )


# --------------------------------------------------- Content Opportunity ----
class ContentOpportunityOut(BaseModel):
    id: int
    trend_id: int
    brand_id: int
    platform: str
    format: str
    title: str
    angle: str
    content_idea: str
    target_audience: str
    suggested_timing: str
    reason: str
    ai_generated: bool
    created_at: dt.datetime

    @classmethod
    def from_orm_obj(cls, obj):
        return cls(
            id=obj.id, trend_id=obj.trend_id, brand_id=obj.brand_id, platform=obj.platform,
            format=obj.format, title=obj.title, angle=obj.angle, content_idea=obj.content_idea,
            target_audience=obj.target_audience, suggested_timing=obj.suggested_timing,
            reason=obj.reason, ai_generated=obj.ai_generated, created_at=obj.created_at,
        )


# ------------------------------------------------------- Generated Content --
class GeneratedContentOut(BaseModel):
    id: int
    content_opportunity_id: int
    hook: str
    main_content: str
    caption: str
    cta: str
    hashtags: List[str]
    visual_direction: str
    video_script: str
    version: int
    ai_generated: bool
    created_at: dt.datetime

    @classmethod
    def from_orm_obj(cls, obj):
        return cls(
            id=obj.id, content_opportunity_id=obj.content_opportunity_id, hook=obj.hook,
            main_content=obj.main_content, caption=obj.caption, cta=obj.cta,
            hashtags=obj.hashtags_list(), visual_direction=obj.visual_direction,
            video_script=obj.video_script, version=obj.version, ai_generated=obj.ai_generated,
            created_at=obj.created_at,
        )


class GeneratedContentEdit(BaseModel):
    hook: Optional[str] = None
    main_content: Optional[str] = None
    caption: Optional[str] = None
    cta: Optional[str] = None
    hashtags: Optional[List[str]] = None
    visual_direction: Optional[str] = None
    video_script: Optional[str] = None


# ------------------------------------------------------------ Calendar -----
class CalendarItemOut(BaseModel):
    id: int
    content_opportunity_id: int
    generated_content_id: Optional[int]
    title: str
    platform: str
    format: str
    suggested_date: str
    suggested_time: str
    trend_urgency: str
    status: str
    created_at: dt.datetime

    @classmethod
    def from_orm_obj(cls, obj):
        return cls(
            id=obj.id, content_opportunity_id=obj.content_opportunity_id,
            generated_content_id=obj.generated_content_id, title=obj.title,
            platform=obj.platform, format=obj.format, suggested_date=obj.suggested_date,
            suggested_time=obj.suggested_time, trend_urgency=obj.trend_urgency,
            status=obj.status, created_at=obj.created_at,
        )


class CalendarItemCreate(BaseModel):
    content_opportunity_id: int
    generated_content_id: Optional[int] = None
    suggested_date: Optional[str] = None
    suggested_time: Optional[str] = None
