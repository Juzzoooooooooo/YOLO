"""
Intersection database model
"""
from sqlalchemy import Column, Integer, String, Float, Boolean
from app.core.database import Base


class Intersection(Base):
    """
    Represents a traffic intersection/location in Boac
    """
    __tablename__ = "intersections"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    location_type = Column(String, nullable=False)  # bridge, crossroad
    description = Column(String)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    num_lanes_ns = Column(Integer, default=1)  # North-South lanes
    num_lanes_ew = Column(Integer, default=1)  # East-West lanes
    has_traffic_signal = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
