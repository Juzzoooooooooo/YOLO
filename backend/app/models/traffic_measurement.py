"""
Traffic measurement database model
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class TrafficMeasurement(Base):
    """
    Represents a traffic measurement at a specific point in time during simulation
    """
    __tablename__ = "traffic_measurements"
    
    id = Column(Integer, primary_key=True, index=True)
    simulation_id = Column(Integer, ForeignKey("simulation_runs.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    elapsed_time = Column(Float, default=0.0)  # seconds since simulation start
    
    # Vehicle counts
    vehicle_count = Column(Integer, default=0)
    vehicle_count_ns = Column(Integer, default=0)  # North-South
    vehicle_count_ew = Column(Integer, default=0)  # East-West
    
    # Vehicle type counts
    motorcycles = Column(Integer, default=0)
    cars = Column(Integer, default=0)
    jeepneys = Column(Integer, default=0)
    tricycles = Column(Integer, default=0)
    trucks = Column(Integer, default=0)
    buses = Column(Integer, default=0)
    
    # Traffic metrics
    traffic_density = Column(String, nullable=True)  # LOW, MODERATE, HIGH, VERY_HIGH
    lane_occupancy = Column(Float, default=0.0)  # percentage
    avg_waiting_time = Column(Float, default=0.0)  # seconds
    max_waiting_time = Column(Float, default=0.0)
    queue_length = Column(Integer, default=0)
    traffic_flow_rate = Column(Float, default=0.0)  # vehicles per minute
    congestion_level = Column(String, nullable=True)
    
    # Current signal state
    current_signal_ns = Column(String, nullable=True)  # RED, YELLOW, GREEN
    current_signal_ew = Column(String, nullable=True)
    signal_remaining_time = Column(Float, default=0.0)
    
    # Relationship
    simulation = relationship("SimulationRun", back_populates="measurements")


class VehicleDetection(Base):
    """
    Represents a vehicle detected by YOLO
    """
    __tablename__ = "vehicle_detections"
    
    id = Column(Integer, primary_key=True, index=True)
    simulation_id = Column(Integer, ForeignKey("simulation_runs.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Detection details
    vehicle_class = Column(String, nullable=False)  # car, motorcycle, truck, bus
    confidence = Column(Float, default=0.0)
    
    # Bounding box
    bbox_x = Column(Float, default=0.0)
    bbox_y = Column(Float, default=0.0)
    bbox_width = Column(Float, default=0.0)
    bbox_height = Column(Float, default=0.0)
    
    # Frame information
    frame_number = Column(Integer, default=0)
    video_file = Column(String, nullable=True)
