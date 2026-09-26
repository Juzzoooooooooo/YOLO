"""
Intersection API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.models.intersection import Intersection
from app.schemas.intersection import IntersectionResponse, IntersectionCreate, IntersectionUpdate

router = APIRouter()


@router.get("/", response_model=List[IntersectionResponse])
def list_intersections(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    List all intersections
    """
    intersections = db.query(Intersection).filter(Intersection.is_active == True).offset(skip).limit(limit).all()
    return intersections


@router.get("/{intersection_id}", response_model=IntersectionResponse)
def get_intersection(
    intersection_id: int,
    db: Session = Depends(get_db)
):
    """
    Get intersection by ID
    """
    intersection = db.query(Intersection).filter(Intersection.id == intersection_id).first()
    if not intersection:
        raise HTTPException(status_code=404, detail="Intersection not found")
    return intersection


@router.post("/", response_model=IntersectionResponse, status_code=201)
def create_intersection(
    intersection: IntersectionCreate,
    db: Session = Depends(get_db)
):
    """
    Create new intersection
    """
    # Check if intersection with same name exists
    existing = db.query(Intersection).filter(Intersection.name == intersection.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Intersection with this name already exists")
    
    db_intersection = Intersection(**intersection.dict())
    db.add(db_intersection)
    db.commit()
    db.refresh(db_intersection)
    return db_intersection


@router.patch("/{intersection_id}", response_model=IntersectionResponse)
def update_intersection(
    intersection_id: int,
    intersection_update: IntersectionUpdate,
    db: Session = Depends(get_db)
):
    """
    Update intersection
    """
    db_intersection = db.query(Intersection).filter(Intersection.id == intersection_id).first()
    if not db_intersection:
        raise HTTPException(status_code=404, detail="Intersection not found")
    
    update_data = intersection_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_intersection, field, value)
    
    db.commit()
    db.refresh(db_intersection)
    return db_intersection


@router.delete("/{intersection_id}", status_code=204)
def delete_intersection(
    intersection_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete intersection (soft delete)
    """
    db_intersection = db.query(Intersection).filter(Intersection.id == intersection_id).first()
    if not db_intersection:
        raise HTTPException(status_code=404, detail="Intersection not found")
    
    db_intersection.is_active = False
    db.commit()
    return None
