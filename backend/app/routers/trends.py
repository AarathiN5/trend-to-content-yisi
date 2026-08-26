from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.trend_sync import sync_trends

router = APIRouter(prefix="/api/trends", tags=["trends"])


@router.get("", response_model=list[schemas.TrendOut])
def list_trends(limit: int = Query(12, ge=1, le=50), db: Session = Depends(get_db)):
    trends = sync_trends(db, limit=limit)
    return [schemas.TrendOut.from_orm_obj(t) for t in trends]


@router.get("/{trend_id}", response_model=schemas.TrendOut)
def get_trend(trend_id: int, db: Session = Depends(get_db)):
    trend = db.get(models.Trend, trend_id)
    if not trend:
        raise HTTPException(status_code=404, detail="Trend not found")
    return schemas.TrendOut.from_orm_obj(trend)
