"""
Adaptive Traffic Control Algorithm
This is the core algorithm that determines traffic signal timing based on traffic conditions
"""
from typing import Dict, Tuple
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class TrafficControlAlgorithm:
    """
    Adaptive traffic control algorithm that adjusts signal timing based on real-time traffic conditions
    """
    
    def __init__(self, control_type: str = "adaptive"):
        self.control_type = control_type
        self.min_green_time = settings.SIGNAL_MIN_GREEN
        self.max_green_time = settings.SIGNAL_MAX_GREEN
        self.yellow_time = settings.SIGNAL_YELLOW
        self.all_red_time = settings.SIGNAL_ALL_RED
        
    def calculate_traffic_density(self, vehicle_count: int) -> str:
        """
        Calculate traffic density level based on vehicle count
        """
        return settings.get_density_level(vehicle_count)
    
    def calculate_green_duration(
        self,
        vehicle_count: int,
        opposing_vehicle_count: int,
        waiting_time: float,
        density_level: str
    ) -> int:
        """
        Calculate green signal duration based on traffic conditions
        
        Args:
            vehicle_count: Number of vehicles in current direction
            opposing_vehicle_count: Number of vehicles in opposing direction
            waiting_time: Average waiting time in current direction
            density_level: Traffic density level (LOW, MODERATE, HIGH, VERY_HIGH)
        
        Returns:
            Green signal duration in seconds
        """
        if self.control_type == "fixed":
            return self._calculate_fixed_duration(density_level)
        else:
            return self._calculate_adaptive_duration(
                vehicle_count,
                opposing_vehicle_count,
                waiting_time,
                density_level
            )
    
    def _calculate_fixed_duration(self, density_level: str) -> int:
        """
        Fixed-time control - constant duration based on density level
        """
        return settings.get_green_duration(density_level)
    
    def _calculate_adaptive_duration(
        self,
        vehicle_count: int,
        opposing_vehicle_count: int,
        waiting_time: float,
        density_level: str
    ) -> int:
        """
        Adaptive control - dynamic duration based on multiple factors
        """
        # Start with base duration from density level
        base_duration = settings.get_green_duration(density_level)
        
        # Adjustment factor based on vehicle count ratio
        if opposing_vehicle_count > 0:
            ratio = vehicle_count / opposing_vehicle_count
            if ratio > 2.0:
                # Significantly more vehicles in this direction
                adjustment = 15
            elif ratio > 1.5:
                adjustment = 10
            elif ratio < 0.5:
                # Fewer vehicles, reduce green time
                adjustment = -10
            elif ratio < 0.33:
                adjustment = -15
            else:
                adjustment = 0
        else:
            # No opposing traffic, reduce green time slightly
            adjustment = -5
        
        # Adjustment based on waiting time
        if waiting_time > 60:
            # Very long wait, increase green time
            adjustment += 10
        elif waiting_time > 45:
            adjustment += 5
        elif waiting_time < 15:
            # Short wait, can reduce
            adjustment -= 5
        
        # Calculate final duration
        duration = base_duration + adjustment
        
        # Apply constraints
        duration = max(self.min_green_time, min(self.max_green_time, duration))
        
        logger.info(
            f"Adaptive duration: base={base_duration}, adjustment={adjustment}, "
            f"final={duration}, vehicles={vehicle_count}, opposing={opposing_vehicle_count}, "
            f"wait_time={waiting_time:.1f}s"
        )
        
        return duration
    
    def should_extend_green(
        self,
        current_duration: float,
        vehicle_count: int,
        queue_length: int,
        max_duration: int
    ) -> Tuple[bool, str]:
        """
        Determine if green signal should be extended
        
        Returns:
            (should_extend, reason)
        """
        if current_duration >= max_duration:
            return False, "Maximum duration reached"
        
        if queue_length > 15 and current_duration < max_duration - 10:
            return True, "Long queue detected"
        
        if vehicle_count > 20 and current_duration < max_duration - 5:
            return True, "High vehicle count"
        
        return False, "No extension needed"
    
    def should_early_terminate(
        self,
        current_duration: float,
        vehicle_count: int,
        opposing_vehicle_count: int,
        min_duration: int
    ) -> Tuple[bool, str]:
        """
        Determine if green signal should terminate early
        
        Returns:
            (should_terminate, reason)
        """
        if current_duration < min_duration:
            return False, "Minimum duration not reached"
        
        if vehicle_count == 0 and opposing_vehicle_count > 10:
            return True, "No vehicles and high opposing traffic"
        
        if vehicle_count < 2 and opposing_vehicle_count > 15:
            return True, "Very low traffic with high opposing demand"
        
        return False, "No early termination"
    
    def get_phase_sequence(self) -> list:
        """
        Get the safe signal phase sequence to prevent conflicts
        
        Returns:
            List of phase dictionaries with direction and phase
        """
        return [
            {"direction": "north_south", "phase": "GREEN"},
            {"direction": "north_south", "phase": "YELLOW"},
            {"direction": "north_south", "phase": "RED"},
            {"direction": "all", "phase": "RED"},  # All-red clearance
            {"direction": "east_west", "phase": "GREEN"},
            {"direction": "east_west", "phase": "YELLOW"},
            {"direction": "east_west", "phase": "RED"},
            {"direction": "all", "phase": "RED"},  # All-red clearance
        ]
    
    def validate_signal_state(self, signal_ns: str, signal_ew: str) -> bool:
        """
        Validate that signal states are safe (no conflicting greens)
        
        Returns:
            True if safe, False if conflict detected
        """
        # Both directions cannot be GREEN simultaneously
        if signal_ns == "GREEN" and signal_ew == "GREEN":
            logger.error("SAFETY VIOLATION: Both directions GREEN!")
            return False
        
        # Both directions cannot be YELLOW simultaneously
        if signal_ns == "YELLOW" and signal_ew == "YELLOW":
            logger.error("SAFETY VIOLATION: Both directions YELLOW!")
            return False
        
        return True
    
    def calculate_congestion_level(
        self,
        vehicle_count: int,
        queue_length: int,
        avg_waiting_time: float,
        lane_occupancy: float
    ) -> str:
        """
        Calculate overall congestion level based on multiple factors
        """
        score = 0
        
        # Vehicle count factor
        if vehicle_count > 20:
            score += 3
        elif vehicle_count > 15:
            score += 2
        elif vehicle_count > 10:
            score += 1
        
        # Queue length factor
        if queue_length > 15:
            score += 3
        elif queue_length > 10:
            score += 2
        elif queue_length > 5:
            score += 1
        
        # Waiting time factor
        if avg_waiting_time > 60:
            score += 3
        elif avg_waiting_time > 45:
            score += 2
        elif avg_waiting_time > 30:
            score += 1
        
        # Lane occupancy factor
        if lane_occupancy > 80:
            score += 3
        elif lane_occupancy > 60:
            score += 2
        elif lane_occupancy > 40:
            score += 1
        
        # Map score to congestion level
        if score >= 9:
            return "CRITICAL"
        elif score >= 6:
            return "HIGH"
        elif score >= 3:
            return "MODERATE"
        else:
            return "LOW"
