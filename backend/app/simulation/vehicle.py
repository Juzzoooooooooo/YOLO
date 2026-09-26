"""
Vehicle model for simulation
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional


class VehicleType(Enum):
    """Vehicle types"""
    MOTORCYCLE = "motorcycle"
    CAR = "car"
    JEEPNEY = "jeepney"
    TRICYCLE = "tricycle"
    TRUCK = "truck"
    BUS = "bus"


@dataclass
class Vehicle:
    """
    Represents a single vehicle in the simulation
    """
    vehicle_id: str
    vehicle_type: VehicleType
    direction: str  # north_south, east_west
    spawn_time: float
    
    # Position and movement
    position: float = 0.0  # Position along route (0-100)
    speed: float = 10.0  # Units per second
    state: str = "waiting"  # waiting, moving, completed
    
    # Timing
    waiting_time: float = 0.0
    exit_time: Optional[float] = None
    
    def get_length(self) -> float:
        """Get vehicle length in meters"""
        lengths = {
            VehicleType.MOTORCYCLE: 2.0,
            VehicleType.CAR: 4.5,
            VehicleType.JEEPNEY: 5.5,
            VehicleType.TRICYCLE: 3.0,
            VehicleType.TRUCK: 7.0,
            VehicleType.BUS: 10.0
        }
        return lengths.get(self.vehicle_type, 4.5)
    
    def get_speed_factor(self) -> float:
        """Get relative speed factor (1.0 = normal)"""
        factors = {
            VehicleType.MOTORCYCLE: 1.2,
            VehicleType.CAR: 1.0,
            VehicleType.JEEPNEY: 0.9,
            VehicleType.TRICYCLE: 0.8,
            VehicleType.TRUCK: 0.7,
            VehicleType.BUS: 0.8
        }
        return factors.get(self.vehicle_type, 1.0)
