import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/brands", tags=["brands"])


@router.post("", response_model=schemas.BrandOut)
def create_brand(payload: schemas.BrandCreate, db: Session = Depends(get_db)):
    brand = models.Brand(
        name=payload.name, industry=payload.industry, products=payload.products,
        target_audience=payload.target_audience, location=payload.location,
        platforms=json.dumps(payload.platforms), tone=payload.tone,
        description=payload.description,
    )
    db.add(brand)
    db.commit()
    db.refresh(brand)
    return schemas.BrandOut.from_orm_obj(brand)


@router.get("", response_model=list[schemas.BrandOut])
def list_brands(db: Session = Depends(get_db)):
    brands = db.query(models.Brand).order_by(models.Brand.created_at.desc()).all()
    return [schemas.BrandOut.from_orm_obj(b) for b in brands]


@router.get("/{brand_id}", response_model=schemas.BrandOut)
def get_brand(brand_id: int, db: Session = Depends(get_db)):
    brand = db.get(models.Brand, brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")
    return schemas.BrandOut.from_orm_obj(brand)


@router.put("/{brand_id}", response_model=schemas.BrandOut)
def update_brand(brand_id: int, payload: schemas.BrandCreate, db: Session = Depends(get_db)):
    brand = db.get(models.Brand, brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")
    brand.name = payload.name
    brand.industry = payload.industry
    brand.products = payload.products
    brand.target_audience = payload.target_audience
    brand.location = payload.location
    brand.platforms = json.dumps(payload.platforms)
    brand.tone = payload.tone
    brand.description = payload.description
    db.commit()
    db.refresh(brand)
    return schemas.BrandOut.from_orm_obj(brand)
