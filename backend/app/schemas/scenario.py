"""
Scenario Pydantic schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class ScenarioBase(BaseModel):
    name: str
    description: Optional[str] = None
    density_level: str = Field(..., pattern="^(LOW|MODERATE|HIGH|VERY_HIGH)$")
    initial_vehicle_count: int = Field(default=0, ge=0)
    vehicle_arrival_rate: float = Field(default=5.0, ge=0.0)
    motorcycle_percentage: float = Field(default=30.0, ge=0.0, le=100.0)
    car_percentage: float = Field(default=40.0, ge=0.0, le=100.0)
    jeepney_percentage: float = Field(default=15.0, ge=0.0, le=100.0)
    tricycle_percentage: float = Field(default=10.0, ge=0.0, le=100.0)
    truck_percentage: float = Field(default=5.0, ge=0.0, le=100.0)
    pedestrian_count: int = Field(default=0, ge=0)
    lane_occupancy: float = Field(default=50.0, ge=0.0, le=100.0)
    parameters: Optional[Dict[str, Any]] = None
    is_preset: bool = True


class ScenarioCreate(ScenarioBase):
    pass


class ScenarioUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    density_level: Optional[str] = None
    initial_vehicle_count: Optional[int] = None
    vehicle_arrival_rate: Optional[float] = None
    motorcycle_percentage: Optional[float] = None
    car_percentage: Optional[float] = None
    jeepney_percentage: Optional[float] = None
    tricycle_percentage: Optional[float] = None
    truck_percentage: Optional[float] = None
    pedestrian_count: Optional[int] = None
    lane_occupancy: Optional[float] = None
    parameters: Optional[Dict[str, Any]] = None


class ScenarioResponse(ScenarioBase):
    id: int
    
    class Config:
        from_attributes = True
