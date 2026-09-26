"""
Intersection Pydantic schemas
"""
from pydantic import BaseModel, Field
from typing import Optional


class IntersectionBase(BaseModel):
    name: str
    location_type: str
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    num_lanes_ns: int = 1
    num_lanes_ew: int = 1
    has_traffic_signal: bool = False
    is_active: bool = True


class IntersectionCreate(IntersectionBase):
    pass


class IntersectionUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    num_lanes_ns: Optional[int] = None
    num_lanes_ew: Optional[int] = None
    has_traffic_signal: Optional[bool] = None
    is_active: Optional[bool] = None


class IntersectionResponse(IntersectionBase):
    id: int
    
    class Config:
        from_attributes = True
