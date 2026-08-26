import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services import llm_service

router = APIRouter(prefix="/api/trends", tags=["analysis"])


def _get_or_create_analysis(db: Session, trend: models.Trend, brand: models.Brand) -> models.TrendAnalysis:
    existing = (
        db.query(models.TrendAnalysis)
        .filter(models.TrendAnalysis.trend_id == trend.id, models.TrendAnalysis.brand_id == brand.id)
        .order_by(models.TrendAnalysis.created_at.desc())
        .first()
    )
    if existing:
        return existing

    result = llm_service.analyze_trend(trend=trend, brand=brand)
    row = models.TrendAnalysis(
        trend_id=trend.id, brand_id=brand.id,
        meaning=result["meaning"], why_trending=result["why_trending"],
        usage_patterns=result["usage_patterns"], relevant_audience=result["relevant_audience"],
        brand_applications=json.dumps(result["brand_applications"]),
        risks=json.dumps(result["risks"]), is_suitable=result["is_suitable"],
        brand_relevance=result["brand_relevance"], audience_relevance=result["audience_relevance"],
        content_potential=result["content_potential"], trend_momentum_score=result["trend_momentum_score"],
        overall_score=result["overall_score"], score_explanation=result["score_explanation"],
        ai_generated=result["ai_generated"],
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.post("/{trend_id}/analysis", response_model=schemas.TrendAnalysisOut)
def create_analysis(trend_id: int, brand_id: int = Query(...), regenerate: bool = Query(False),
                     db: Session = Depends(get_db)):
    trend = db.get(models.Trend, trend_id)
    brand = db.get(models.Brand, brand_id)
    if not trend or not brand:
        raise HTTPException(status_code=404, detail="Trend or brand not found")

    if regenerate:
        db.query(models.TrendAnalysis).filter(
            models.TrendAnalysis.trend_id == trend_id, models.TrendAnalysis.brand_id == brand_id
        ).delete()
        db.commit()

    analysis = _get_or_create_analysis(db, trend, brand)
    return schemas.TrendAnalysisOut.from_orm_obj(analysis)


@router.get("/{trend_id}/analysis", response_model=schemas.TrendAnalysisOut)
def get_analysis(trend_id: int, brand_id: int = Query(...), db: Session = Depends(get_db)):
    analysis = (
        db.query(models.TrendAnalysis)
        .filter(models.TrendAnalysis.trend_id == trend_id, models.TrendAnalysis.brand_id == brand_id)
        .order_by(models.TrendAnalysis.created_at.desc())
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis yet — POST to this endpoint first")
    return schemas.TrendAnalysisOut.from_orm_obj(analysis)
