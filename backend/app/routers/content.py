import json

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services import llm_service
from .analysis import _get_or_create_analysis

router = APIRouter(prefix="/api", tags=["content"])


# -------------------------------------------------------- Opportunities ----
@router.post("/trends/{trend_id}/opportunities", response_model=list[schemas.ContentOpportunityOut])
def create_opportunities(trend_id: int, brand_id: int = Query(...), regenerate: bool = Query(False),
                          db: Session = Depends(get_db)):
    trend = db.get(models.Trend, trend_id)
    brand = db.get(models.Brand, brand_id)
    if not trend or not brand:
        raise HTTPException(status_code=404, detail="Trend or brand not found")

    existing = (
        db.query(models.ContentOpportunity)
        .filter(models.ContentOpportunity.trend_id == trend_id, models.ContentOpportunity.brand_id == brand_id)
        .all()
    )
    if existing and not regenerate:
        return [schemas.ContentOpportunityOut.from_orm_obj(o) for o in existing]

    if regenerate and existing:
        for o in existing:
            db.delete(o)
        db.commit()

    analysis = _get_or_create_analysis(db, trend, brand)
    analysis_dict = {
        "meaning": analysis.meaning,
        "brand_applications": analysis.brand_applications_list(),
        "overall_score": analysis.overall_score,
    }

    opportunities_data = llm_service.generate_content_opportunities(trend=trend, brand=brand, analysis=analysis_dict)

    rows = []
    for od in opportunities_data:
        row = models.ContentOpportunity(
            trend_id=trend.id, brand_id=brand.id, platform=od["platform"], format=od["format"],
            title=od["title"], angle=od["angle"], content_idea=od["content_idea"],
            target_audience=od["target_audience"], suggested_timing=od["suggested_timing"],
            reason=od["reason"], ai_generated=od["ai_generated"],
        )
        db.add(row)
        rows.append(row)
    db.commit()
    for row in rows:
        db.refresh(row)
    return [schemas.ContentOpportunityOut.from_orm_obj(o) for o in rows]


@router.get("/trends/{trend_id}/opportunities", response_model=list[schemas.ContentOpportunityOut])
def list_opportunities(trend_id: int, brand_id: int = Query(...), db: Session = Depends(get_db)):
    rows = (
        db.query(models.ContentOpportunity)
        .filter(models.ContentOpportunity.trend_id == trend_id, models.ContentOpportunity.brand_id == brand_id)
        .all()
    )
    return [schemas.ContentOpportunityOut.from_orm_obj(o) for o in rows]


@router.get("/opportunities/{opportunity_id}", response_model=schemas.ContentOpportunityOut)
def get_opportunity(opportunity_id: int, db: Session = Depends(get_db)):
    row = db.get(models.ContentOpportunity, opportunity_id)
    if not row:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return schemas.ContentOpportunityOut.from_orm_obj(row)


# ---------------------------------------------------------- Generation ----
@router.post("/content/generate", response_model=schemas.GeneratedContentOut)
def generate_content(opportunity_id: int = Body(..., embed=True), db: Session = Depends(get_db)):
    opportunity = db.get(models.ContentOpportunity, opportunity_id)
    if not opportunity:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    brand = db.get(models.Brand, opportunity.brand_id)
    trend = db.get(models.Trend, opportunity.trend_id)

    result = llm_service.generate_full_content(opportunity=opportunity, brand=brand, trend=trend)

    prior_versions = (
        db.query(models.GeneratedContent)
        .filter(models.GeneratedContent.content_opportunity_id == opportunity_id)
        .count()
    )

    row = models.GeneratedContent(
        content_opportunity_id=opportunity_id, hook=result["hook"], main_content=result["main_content"],
        caption=result["caption"], cta=result["cta"], hashtags=json.dumps(result["hashtags"]),
        visual_direction=result["visual_direction"], video_script=result["video_script"],
        version=prior_versions + 1, ai_generated=result["ai_generated"],
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return schemas.GeneratedContentOut.from_orm_obj(row)


@router.get("/content/opportunity/{opportunity_id}", response_model=list[schemas.GeneratedContentOut])
def list_generated_content(opportunity_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(models.GeneratedContent)
        .filter(models.GeneratedContent.content_opportunity_id == opportunity_id)
        .order_by(models.GeneratedContent.version.desc())
        .all()
    )
    return [schemas.GeneratedContentOut.from_orm_obj(r) for r in rows]


@router.put("/content/{generated_content_id}", response_model=schemas.GeneratedContentOut)
def edit_generated_content(generated_content_id: int, payload: schemas.GeneratedContentEdit,
                            db: Session = Depends(get_db)):
    row = db.get(models.GeneratedContent, generated_content_id)
    if not row:
        raise HTTPException(status_code=404, detail="Generated content not found")

    data = payload.model_dump(exclude_unset=True)
    if "hashtags" in data:
        row.hashtags = json.dumps(data.pop("hashtags"))
    for field, value in data.items():
        setattr(row, field, value)

    db.commit()
    db.refresh(row)
    return schemas.GeneratedContentOut.from_orm_obj(row)
