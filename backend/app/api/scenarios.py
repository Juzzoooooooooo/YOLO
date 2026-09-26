"""
Scenario API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.models.scenario import Scenario
from app.schemas.scenario import ScenarioResponse, ScenarioCreate, ScenarioUpdate

router = APIRouter()


@router.get("/", response_model=List[ScenarioResponse])
def list_scenarios(
    skip: int = 0,
    limit: int = 100,
    preset_only: bool = False,
    db: Session = Depends(get_db)
):
    """
    List all scenarios
    """
    query = db.query(Scenario)
    if preset_only:
        query = query.filter(Scenario.is_preset == 1)
    scenarios = query.offset(skip).limit(limit).all()
    return scenarios


@router.get("/{scenario_id}", response_model=ScenarioResponse)
def get_scenario(
    scenario_id: int,
    db: Session = Depends(get_db)
):
    """
    Get scenario by ID
    """
    scenario = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return scenario


@router.post("/", response_model=ScenarioResponse, status_code=201)
def create_scenario(
    scenario: ScenarioCreate,
    db: Session = Depends(get_db)
):
    """
    Create new scenario
    """
    # Validate vehicle percentages sum to 100
    total_percentage = (
        scenario.motorcycle_percentage +
        scenario.car_percentage +
        scenario.jeepney_percentage +
        scenario.tricycle_percentage +
        scenario.truck_percentage
    )
    
    if abs(total_percentage - 100.0) > 0.1:
        raise HTTPException(
            status_code=400,
            detail=f"Vehicle type percentages must sum to 100, got {total_percentage}"
        )
    
    # Check if scenario with same name exists
    existing = db.query(Scenario).filter(Scenario.name == scenario.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Scenario with this name already exists")
    
    db_scenario = Scenario(**scenario.dict())
    db.add(db_scenario)
    db.commit()
    db.refresh(db_scenario)
    return db_scenario


@router.patch("/{scenario_id}", response_model=ScenarioResponse)
def update_scenario(
    scenario_id: int,
    scenario_update: ScenarioUpdate,
    db: Session = Depends(get_db)
):
    """
    Update scenario
    """
    db_scenario = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if not db_scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    
    update_data = scenario_update.dict(exclude_unset=True)
    
    # If updating vehicle percentages, validate they sum to 100
    if any(key.endswith('_percentage') for key in update_data.keys()):
        # Get current values
        current = {
            'motorcycle_percentage': db_scenario.motorcycle_percentage,
            'car_percentage': db_scenario.car_percentage,
            'jeepney_percentage': db_scenario.jeepney_percentage,
            'tricycle_percentage': db_scenario.tricycle_percentage,
            'truck_percentage': db_scenario.truck_percentage
        }
        # Update with new values
        current.update({k: v for k, v in update_data.items() if k.endswith('_percentage')})
        
        total = sum(current.values())
        if abs(total - 100.0) > 0.1:
            raise HTTPException(
                status_code=400,
                detail=f"Vehicle type percentages must sum to 100, got {total}"
            )
    
    for field, value in update_data.items():
        setattr(db_scenario, field, value)
    
    db.commit()
    db.refresh(db_scenario)
    return db_scenario


@router.delete("/{scenario_id}", status_code=204)
def delete_scenario(
    scenario_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete scenario
    """
    db_scenario = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if not db_scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    
    # Don't allow deleting preset scenarios
    if db_scenario.is_preset:
        raise HTTPException(status_code=400, detail="Cannot delete preset scenarios")
    
    db.delete(db_scenario)
    db.commit()
    return None
