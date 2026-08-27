"""
ORM models.

Brand              -> the marketer's brand profile (onboarding)
Trend              -> a trending word/phrase pulled from a TrendProvider
TrendAnalysis      -> LLM interpretation of a trend + relevance scores, for one brand
ContentOpportunity -> a recommended piece of content (platform + format + angle)
GeneratedContent   -> the full generated content package for one opportunity
ContentCalendarItem-> a scheduled/recommended publish slot for an opportunity
"""
import datetime as dt
import json

from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
)
from sqlalchemy.orm import relationship

from .database import Base


def _utcnow():
    return dt.datetime.utcnow()


class JSONListMixin:
    """Small helper so we can store simple lists in a TEXT column without
    pulling in a JSON column type that behaves differently across DBs."""

    @staticmethod
    def dump(value):
        return json.dumps(value or [])

    @staticmethod
    def load(value):
        if not value:
            return []
        try:
            return json.loads(value)
        except (TypeError, ValueError):
            return []


class Brand(Base):
    __tablename__ = "brands"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    industry = Column(String(120), nullable=False)
    products = Column(Text, default="")            # free text, e.g. "Face serums, moisturizers, sunscreen"
    target_audience = Column(Text, default="")      # free text, e.g. "Women 18-30, India"
    location = Column(String(120), default="")
    platforms = Column(Text, default="[]")          # JSON list, e.g. ["Instagram", "YouTube"]
    tone = Column(String(200), default="")          # e.g. "Friendly, youthful, educational"
    description = Column(Text, default="")
    created_at = Column(DateTime, default=_utcnow)

    analyses = relationship("TrendAnalysis", back_populates="brand", cascade="all, delete-orphan")
    opportunities = relationship("ContentOpportunity", back_populates="brand", cascade="all, delete-orphan")

    def platforms_list(self):
        return JSONListMixin.load(self.platforms)


class Trend(Base):
    __tablename__ = "trends"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, index=True)
    category = Column(String(80), default="Cultural / Social Media")
    status = Column(String(40), default="Rising")           # Rising | Peaking | Cooling
    momentum = Column(Integer, default=50)                  # 0-100, from the provider
    source = Column(String(80), default="Demo Dataset")
    summary = Column(Text, default="")                      # short factual blurb from the provider (NOT ai-authored)
    keywords = Column(Text, default="[]")                   # JSON list of related keywords/phrases
    detected_at = Column(DateTime, default=_utcnow)

    analyses = relationship("TrendAnalysis", back_populates="trend", cascade="all, delete-orphan")
    opportunities = relationship("ContentOpportunity", back_populates="trend", cascade="all, delete-orphan")

    def keywords_list(self):
        return JSONListMixin.load(self.keywords)


class TrendAnalysis(Base):
    __tablename__ = "trend_analyses"

    id = Column(Integer, primary_key=True, index=True)
    trend_id = Column(Integer, ForeignKey("trends.id"), nullable=False)
    brand_id = Column(Integer, ForeignKey("brands.id"), nullable=False)

    # --- AI interpretation (clearly separated from Trend.summary, which is provider-sourced) ---
    meaning = Column(Text, default="")
    why_trending = Column(Text, default="")
    usage_patterns = Column(Text, default="")
    relevant_audience = Column(Text, default="")
    brand_applications = Column(Text, default="[]")   # JSON list of strings
    risks = Column(Text, default="[]")                # JSON list of strings
    is_suitable = Column(Boolean, default=True)

    # --- Scoring ---
    brand_relevance = Column(Integer, default=0)
    audience_relevance = Column(Integer, default=0)
    content_potential = Column(Integer, default=0)
    trend_momentum_score = Column(Integer, default=0)
    overall_score = Column(Integer, default=0)
    score_explanation = Column(Text, default="")

    ai_generated = Column(Boolean, default=False)   # False = deterministic fallback, no LLM call made
    created_at = Column(DateTime, default=_utcnow)

    trend = relationship("Trend", back_populates="analyses")
    brand = relationship("Brand", back_populates="analyses")

    def brand_applications_list(self):
        return JSONListMixin.load(self.brand_applications)

    def risks_list(self):
        return JSONListMixin.load(self.risks)


class ContentOpportunity(Base):
    __tablename__ = "content_opportunities"

    id = Column(Integer, primary_key=True, index=True)
    trend_id = Column(Integer, ForeignKey("trends.id"), nullable=False)
    brand_id = Column(Integer, ForeignKey("brands.id"), nullable=False)

    platform = Column(String(60), default="Instagram")
    format = Column(String(60), default="Reel")
    title = Column(String(200), default="")
    angle = Column(String(120), default="")
    content_idea = Column(Text, default="")
    target_audience = Column(Text, default="")
    suggested_timing = Column(String(120), default="")
    reason = Column(Text, default="")
    ai_generated = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow)

    trend = relationship("Trend", back_populates="opportunities")
    brand = relationship("Brand", back_populates="opportunities")
    generated_contents = relationship("GeneratedContent", back_populates="opportunity", cascade="all, delete-orphan")
    calendar_items = relationship("ContentCalendarItem", back_populates="opportunity", cascade="all, delete-orphan")


class GeneratedContent(Base):
    __tablename__ = "generated_contents"

    id = Column(Integer, primary_key=True, index=True)
    content_opportunity_id = Column(Integer, ForeignKey("content_opportunities.id"), nullable=False)

    hook = Column(Text, default="")
    main_content = Column(Text, default="")       # script / body / carousel slide copy, etc.
    caption = Column(Text, default="")
    cta = Column(Text, default="")
    hashtags = Column(Text, default="[]")          # JSON list
    visual_direction = Column(Text, default="")
    video_script = Column(Text, default="")        # optional, empty string when not applicable
    version = Column(Integer, default=1)
    ai_generated = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow)

    opportunity = relationship("ContentOpportunity", back_populates="generated_contents")

    def hashtags_list(self):
        return JSONListMixin.load(self.hashtags)


class ContentCalendarItem(Base):
    __tablename__ = "content_calendar_items"

    id = Column(Integer, primary_key=True, index=True)
    content_opportunity_id = Column(Integer, ForeignKey("content_opportunities.id"), nullable=False)
    generated_content_id = Column(Integer, ForeignKey("generated_contents.id"), nullable=True)

    title = Column(String(200), default="")
    platform = Column(String(60), default="")
    format = Column(String(60), default="")
    suggested_date = Column(String(20), default="")   # ISO date string, kept simple for the MVP
    suggested_time = Column(String(20), default="")   # e.g. "18:30"
    trend_urgency = Column(String(20), default="Medium")  # High | Medium | Low
    status = Column(String(20), default="Planned")        # Planned | Generated | Scheduled
    created_at = Column(DateTime, default=_utcnow)

    opportunity = relationship("ContentOpportunity", back_populates="calendar_items")
