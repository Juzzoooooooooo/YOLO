"""
Simulation database model
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class SimulationRun(Base):
    """
    Represents a single simulation execution
    """
    __tablename__ = "simulation_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    intersection_id = Column(Integer, ForeignKey("intersections.id"), nullable=False)
    scenario_id = Column(Integer, ForeignKey("scenarios.id"), nullable=False)
    
    # Simulation metadata
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    duration_seconds = Column(Float, default=0.0)
    status = Column(String, default="created")  # created, running, paused, completed, failed
    
    # Simulation mode
    mode = Column(String, default="simulation")  # simulation, yolo, demo
    
    # Control algorithm
    control_type = Column(String, default="adaptive")  # fixed, adaptive
    
    # Results summary
    total_vehicles = Column(Integer, default=0)
    avg_vehicle_count = Column(Float, default=0.0)
    max_vehicle_count = Column(Integer, default=0)
    avg_waiting_time = Column(Float, default=0.0)  # seconds
    max_waiting_time = Column(Float, default=0.0)
    total_waiting_time = Column(Float, default=0.0)
    avg_queue_length = Column(Float, default=0.0)
    max_queue_length = Column(Integer, default=0)
    traffic_flow_rate = Column(Float, default=0.0)  # vehicles per minute
    avg_congestion_level = Column(String, nullable=True)
    congestion_duration = Column(Float, default=0.0)  # seconds
    signal_changes = Column(Integer, default=0)
    avg_green_duration = Column(Float, default=0.0)
    vehicle_throughput = Column(Integer, default=0)
    
    # Additional data stored as JSON
    simulation_metadata = Column(JSON, nullable=True)
    
    # Relationships
    intersection = relationship("Intersection")
    scenario = relationship("Scenario")
    measurements = relationship("TrafficMeasurement", back_populates="simulation")


class SignalPhase(Base):
    """
    Represents a traffic signal phase change during simulation
    """
    __tablename__ = "signal_phases"
    
    id = Column(Integer, primary_key=True, index=True)
    simulation_id = Column(Integer, ForeignKey("simulation_runs.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Signal state
    direction = Column(String, nullable=False)  # north_south, east_west
    phase = Column(String, nullable=False)  # red, yellow, green
    duration = Column(Float, default=0.0)  # seconds
    
    # Traffic conditions at time of change
    vehicle_count = Column(Integer, default=0)
    traffic_density = Column(String, nullable=True)
    waiting_vehicles = Column(Integer, default=0)
    
    # Decision metadata
    decision_reason = Column(String, nullable=True)
