import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/calendar", tags=["calendar"])

# Simple, clearly-labeled heuristic slot suggestions — NOT a claim of
# statistically optimal timing, just a sane default per platform so the
# calendar isn't empty. Real deployments should replace this with the
# brand's own historical posting-performance data.
_PLATFORM_DEFAULT_TIME = {
    "instagram": "18:30",
    "tiktok": "19:00",
    "youtube": "15:00",
    "youtube shorts": "15:00",
    "facebook": "13:00",
    "x": "12:00",
    "twitter": "12:00",
    "linkedin": "09:30",
}


def _urgency_from_trend(trend: models.Trend) -> str:
    if trend.momentum >= 80 or trend.status == "Peaking":
        return "High"
    if trend.momentum >= 50:
        return "Medium"
    return "Low"


def _suggested_date(trend: models.Trend) -> str:
    days_out = {"High": 1, "Medium": 3, "Low": 5}[_urgency_from_trend(trend)]
    return (dt.date.today() + dt.timedelta(days=days_out)).isoformat()


@router.get("", response_model=list[schemas.CalendarItemOut])
def list_calendar_items(brand_id: int = Query(...), db: Session = Depends(get_db)):
    rows = (
        db.query(models.ContentCalendarItem)
        .join(models.ContentOpportunity, models.ContentCalendarItem.content_opportunity_id == models.ContentOpportunity.id)
        .filter(models.ContentOpportunity.brand_id == brand_id)
        .order_by(models.ContentCalendarItem.suggested_date.asc())
        .all()
    )
    return [schemas.CalendarItemOut.from_orm_obj(r) for r in rows]


@router.post("", response_model=schemas.CalendarItemOut)
def add_calendar_item(payload: schemas.CalendarItemCreate, db: Session = Depends(get_db)):
    opportunity = db.get(models.ContentOpportunity, payload.content_opportunity_id)
    if not opportunity:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    trend = db.get(models.Trend, opportunity.trend_id)

    suggested_date = payload.suggested_date or _suggested_date(trend)
    suggested_time = payload.suggested_time or _PLATFORM_DEFAULT_TIME.get(opportunity.platform.lower(), "17:00")
    status = "Generated" if payload.generated_content_id else "Planned"

    row = models.ContentCalendarItem(
        content_opportunity_id=opportunity.id,
        generated_content_id=payload.generated_content_id,
        title=opportunity.title, platform=opportunity.platform, format=opportunity.format,
        suggested_date=suggested_date, suggested_time=suggested_time,
        trend_urgency=_urgency_from_trend(trend), status=status,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return schemas.CalendarItemOut.from_orm_obj(row)


@router.put("/{item_id}", response_model=schemas.CalendarItemOut)
def update_calendar_item(item_id: int, payload: dict, db: Session = Depends(get_db)):
    row = db.get(models.ContentCalendarItem, item_id)
    if not row:
        raise HTTPException(status_code=404, detail="Calendar item not found")
    for field in ("suggested_date", "suggested_time", "status", "generated_content_id"):
        if field in payload:
            setattr(row, field, payload[field])
    db.commit()
    db.refresh(row)
    return schemas.CalendarItemOut.from_orm_obj(row)


@router.delete("/{item_id}")
def delete_calendar_item(item_id: int, db: Session = Depends(get_db)):
    row = db.get(models.ContentCalendarItem, item_id)
    if not row:
        raise HTTPException(status_code=404, detail="Calendar item not found")
    db.delete(row)
    db.commit()
    return {"ok": True}
