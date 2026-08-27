"""Keeps the `trends` table in sync with whatever TrendProvider is active.

Trends are upserted by name so repeated calls (e.g. dashboard load followed
by the trend discovery page) reuse the same row/id instead of creating
duplicates, which keeps foreign keys from TrendAnalysis/ContentOpportunity
stable across a session.
"""
import json
from typing import List

from sqlalchemy.orm import Session

from .. import models
from .trend_providers import get_provider


def sync_trends(db: Session, limit: int = 12) -> List[models.Trend]:
    provider = get_provider()
    trend_data_list = provider.get_trending(limit=limit)

    synced = []
    for td in trend_data_list:
        existing = db.query(models.Trend).filter(models.Trend.name == td.name).first()
        if existing:
            existing.category = td.category
            existing.status = td.status
            existing.momentum = td.momentum
            existing.source = td.source
            existing.summary = td.summary
            existing.keywords = json.dumps(td.keywords)
            synced.append(existing)
        else:
            row = models.Trend(
                name=td.name, category=td.category, status=td.status, momentum=td.momentum,
                source=td.source, summary=td.summary, keywords=json.dumps(td.keywords),
            )
            db.add(row)
            synced.append(row)
    db.commit()
    for row in synced:
        db.refresh(row)

    # preserve provider order (momentum/rank order), not insertion order
    order = {td.name: i for i, td in enumerate(trend_data_list)}
    synced.sort(key=lambda r: order.get(r.name, 999))
    return synced
