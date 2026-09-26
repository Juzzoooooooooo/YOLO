"""
Traffic scenario database model
"""
from sqlalchemy import Column, Integer, String, Float, JSON
from app.core.database import Base


class Scenario(Base):
    """
    Represents a traffic scenario configuration
    """
    __tablename__ = "scenarios"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(String)
    density_level = Column(String, nullable=False)  # LOW, MODERATE, HIGH, VERY_HIGH
    initial_vehicle_count = Column(Integer, default=0)
    vehicle_arrival_rate = Column(Float, default=5.0)  # vehicles per minute
    
    # Vehicle type distribution (percentages, should sum to 100)
    motorcycle_percentage = Column(Float, default=30.0)
    car_percentage = Column(Float, default=40.0)
    jeepney_percentage = Column(Float, default=15.0)
    tricycle_percentage = Column(Float, default=10.0)
    truck_percentage = Column(Float, default=5.0)
    
    pedestrian_count = Column(Integer, default=0)
    lane_occupancy = Column(Float, default=50.0)  # percentage
    
    # Additional parameters stored as JSON
    parameters = Column(JSON, nullable=True)
    
    is_preset = Column(Integer, default=1)  # 1 for presets, 0 for custom
