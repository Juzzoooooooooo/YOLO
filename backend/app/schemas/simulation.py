"""
Simulation Pydantic schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime


class SimulationCreate(BaseModel):
    intersection_id: int
    scenario_id: int
    mode: str = Field(default="simulation", pattern="^(simulation|yolo|demo)$")
    control_type: str = Field(default="adaptive", pattern="^(fixed|adaptive)$")
    duration_seconds: Optional[float] = Field(default=300.0, ge=0.0)


class SimulationStart(BaseModel):
    speed: float = Field(default=1.0, ge=0.1, le=10.0)


class SimulationResponse(BaseModel):
    id: int
    intersection_id: int
    scenario_id: int
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: float
    status: str
    mode: str
    control_type: str
    total_vehicles: int
    avg_vehicle_count: float
    max_vehicle_count: int
    avg_waiting_time: float
    max_waiting_time: float
    avg_queue_length: float
    max_queue_length: int
    traffic_flow_rate: float
    avg_congestion_level: Optional[str] = None
    signal_changes: int
    avg_green_duration: float
    vehicle_throughput: int
    simulation_metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True


class TrafficMetrics(BaseModel):
    """Real-time traffic metrics"""
    simulation_id: int
    elapsed_time: float
    vehicle_count: int
    vehicle_count_ns: int
    vehicle_count_ew: int
    traffic_density: str
    lane_occupancy: float
    avg_waiting_time: float
    max_waiting_time: float
    queue_length: int
    traffic_flow_rate: float
    congestion_level: str
    current_signal_ns: str
    current_signal_ew: str
    signal_remaining_time: float


class SignalState(BaseModel):
    """Traffic signal state"""
    direction: str  # north_south, east_west
    phase: str  # RED, YELLOW, GREEN
    remaining_time: float
    duration: float
    vehicle_count: int
    waiting_vehicles: int
    traffic_density: str
