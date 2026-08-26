from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.trend_sync import sync_trends
from .analysis import _get_or_create_analysis

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _urgency_label(trend: models.Trend) -> str:
    if trend.momentum >= 80 or trend.status == "Peaking":
        return "High"
    if trend.momentum >= 50:
        return "Medium"
    return "Low"


@router.get("")
def get_dashboard(brand_id: int = Query(...), db: Session = Depends(get_db)):
    brand = db.get(models.Brand, brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    trends = sync_trends(db, limit=8)

    # Ensure every one of the top trends has a cached (or freshly computed)
    # analysis for this brand — cheap after the first load since results
    # are stored in the DB and reused.
    scored = []
    for trend in trends:
        analysis = _get_or_create_analysis(db, trend, brand)
        opportunity = (
            db.query(models.ContentOpportunity)
            .filter(models.ContentOpportunity.trend_id == trend.id, models.ContentOpportunity.brand_id == brand.id)
            .first()
        )
        scored.append({
            "trend_id": trend.id,
            "trend_name": trend.name,
            "overall_score": analysis.overall_score,
            "urgency": _urgency_label(trend),
            "suggested_platform": opportunity.platform if opportunity else (brand.platforms_list() or ["Instagram"])[0],
            "suggested_format": opportunity.format if opportunity else None,
            "status": trend.status,
        })

    scored.sort(key=lambda x: x["overall_score"], reverse=True)
    top_opportunities = scored[:4]
    rising_trends = [s for s in scored if s["status"] == "Rising"][:5]

    upcoming = (
        db.query(models.ContentCalendarItem)
        .join(models.ContentOpportunity, models.ContentCalendarItem.content_opportunity_id == models.ContentOpportunity.id)
        .filter(models.ContentOpportunity.brand_id == brand_id)
        .order_by(models.ContentCalendarItem.suggested_date.asc())
        .limit(5)
        .all()
    )

    return {
        "brand": schemas.BrandOut.from_orm_obj(brand),
        "top_opportunities": top_opportunities,
        "rising_trends": rising_trends,
        "upcoming_content": [schemas.CalendarItemOut.from_orm_obj(u) for u in upcoming],
        "highest_opportunity_score": top_opportunities[0]["overall_score"] if top_opportunities else 0,
    }
