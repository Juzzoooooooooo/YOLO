"""
Traffic Simulation Engine
Manages vehicle movement, queues, and traffic flow simulation
"""
import asyncio
import random
import time
from typing import Dict, List, Optional
from datetime import datetime
import logging

from app.simulation.traffic_control_algorithm import TrafficControlAlgorithm
from app.simulation.vehicle import Vehicle, VehicleType
from app.core.config import settings

logger = logging.getLogger(__name__)


class SimulationEngine:
    """
    Main simulation engine that manages traffic flow, vehicles, and signals
    """
    
    def __init__(
        self,
        simulation_id: int,
        intersection_id: int,
        scenario_config: Dict,
        control_type: str = "adaptive"
    ):
        self.simulation_id = simulation_id
        self.intersection_id = intersection_id
        self.scenario_config = scenario_config
        self.control_type = control_type
        
        # Simulation state
        self.is_running = False
        self.is_paused = False
        self.start_time = None
        self.elapsed_time = 0.0
        self.simulation_speed = 1.0
        
        # Traffic control
        self.algorithm = TrafficControlAlgorithm(control_type)
        
        # Vehicles
        self.vehicles: Dict[str, Vehicle] = {}
        self.vehicle_counter = 0
        
        # Queues
        self.queue_ns: List[Vehicle] = []  # North-South queue
        self.queue_ew: List[Vehicle] = []  # East-West queue
        
        # Signal state
        self.current_signal_ns = "RED"
        self.current_signal_ew = "GREEN"
        self.signal_remaining_time = 0.0
        self.current_phase_index = 4  # Start with EW green
        self.phase_sequence = self.algorithm.get_phase_sequence()
        
        # Metrics
        self.total_vehicles_spawned = 0
        self.total_vehicles_completed = 0
        self.total_waiting_time = 0.0
        self.measurements = []
        self.signal_changes = []
        
    def start(self):
        """Start the simulation"""
        self.is_running = True
        self.is_paused = False
        self.start_time = time.time()
        logger.info(f"Simulation {self.simulation_id} started")
    
    def pause(self):
        """Pause the simulation"""
        self.is_paused = True
        logger.info(f"Simulation {self.simulation_id} paused")
    
    def resume(self):
        """Resume the simulation"""
        self.is_paused = False
        logger.info(f"Simulation {self.simulation_id} resumed")
    
    def stop(self):
        """Stop the simulation"""
        self.is_running = False
        logger.info(f"Simulation {self.simulation_id} stopped")
    
    def reset(self):
        """Reset the simulation to initial state"""
        self.vehicles.clear()
        self.queue_ns.clear()
        self.queue_ew.clear()
        self.vehicle_counter = 0
        self.total_vehicles_spawned = 0
        self.total_vehicles_completed = 0
        self.total_waiting_time = 0.0
        self.elapsed_time = 0.0
        self.measurements.clear()
        self.signal_changes.clear()
        self.current_signal_ns = "RED"
        self.current_signal_ew = "GREEN"
        self.signal_remaining_time = 0.0
        logger.info(f"Simulation {self.simulation_id} reset")
    
    async def run_simulation_loop(self, duration: float):
        """
        Main simulation loop
        
        Args:
            duration: Simulation duration in seconds
        """
        logger.info(f"Starting simulation loop for {duration}s")
        
        loop_interval = 0.1  # 100ms update interval
        last_spawn_time = 0.0
        last_measurement_time = 0.0
        measurement_interval = 1.0  # Record metrics every second
        
        while self.is_running and self.elapsed_time < duration:
            if self.is_paused:
                await asyncio.sleep(0.1)
                continue
            
            loop_start = time.time()
            
            # Update elapsed time
            self.elapsed_time += loop_interval * self.simulation_speed
            
            # Spawn new vehicles based on arrival rate
            if self.elapsed_time - last_spawn_time >= 60.0 / self.scenario_config["vehicle_arrival_rate"]:
                self._spawn_vehicle()
                last_spawn_time = self.elapsed_time
            
            # Update vehicle positions and states
            self._update_vehicles(loop_interval * self.simulation_speed)
            
            # Update traffic signals
            self._update_signals(loop_interval * self.simulation_speed)
            
            # Record measurements
            if self.elapsed_time - last_measurement_time >= measurement_interval:
                self._record_measurement()
                last_measurement_time = self.elapsed_time
            
            # Sleep to maintain loop timing
            loop_duration = time.time() - loop_start
            sleep_time = max(0, loop_interval - loop_duration)
            await asyncio.sleep(sleep_time)
        
        self.stop()
        logger.info(f"Simulation loop completed. Total time: {self.elapsed_time:.1f}s")
    
    def _spawn_vehicle(self):
        """Spawn a new vehicle based on scenario configuration"""
        # Determine vehicle type based on percentages
        vehicle_type = self._random_vehicle_type()
        
        # Randomly assign direction
        direction = random.choice(["north_south", "east_west"])
        
        # Create vehicle
        vehicle_id = f"v_{self.vehicle_counter}"
        self.vehicle_counter += 1
        
        vehicle = Vehicle(
            vehicle_id=vehicle_id,
            vehicle_type=vehicle_type,
            direction=direction,
            spawn_time=self.elapsed_time
        )
        
        self.vehicles[vehicle_id] = vehicle
        self.total_vehicles_spawned += 1
        
        # Add to appropriate queue
        if direction == "north_south":
            self.queue_ns.append(vehicle)
        else:
            self.queue_ew.append(vehicle)
        
        logger.debug(f"Spawned vehicle {vehicle_id} ({vehicle_type.value}) going {direction}")
    
    def _random_vehicle_type(self) -> VehicleType:
        """Select random vehicle type based on scenario percentages"""
        rand = random.random() * 100
        cumulative = 0.0
        
        config = self.scenario_config
        
        cumulative += config.get("motorcycle_percentage", 0)
        if rand < cumulative:
            return VehicleType.MOTORCYCLE
        
        cumulative += config.get("car_percentage", 0)
        if rand < cumulative:
            return VehicleType.CAR
        
        cumulative += config.get("jeepney_percentage", 0)
        if rand < cumulative:
            return VehicleType.JEEPNEY
        
        cumulative += config.get("tricycle_percentage", 0)
        if rand < cumulative:
            return VehicleType.TRICYCLE
        
        return VehicleType.TRUCK
    
    def _update_vehicles(self, delta_time: float):
        """Update vehicle positions and states"""
        vehicles_to_remove = []
        
        for vehicle_id, vehicle in self.vehicles.items():
            if vehicle.state == "completed":
                vehicles_to_remove.append(vehicle_id)
                self.total_vehicles_completed += 1
                self.total_waiting_time += vehicle.waiting_time
                continue
            
            # Check if vehicle can proceed
            if vehicle.state == "waiting":
                signal = self.current_signal_ns if vehicle.direction == "north_south" else self.current_signal_ew
                
                if signal == "GREEN":
                    # Check if vehicle is at front of queue
                    queue = self.queue_ns if vehicle.direction == "north_south" else self.queue_ew
                    
                    if queue and queue[0].vehicle_id == vehicle_id:
                        # Vehicle can proceed
                        vehicle.state = "moving"
                        queue.pop(0)
                        logger.debug(f"Vehicle {vehicle_id} proceeding through intersection")
                else:
                    # Vehicle is waiting
                    vehicle.waiting_time += delta_time
            
            elif vehicle.state == "moving":
                # Update position
                vehicle.position += vehicle.speed * delta_time
                
                # Check if vehicle has cleared intersection
                if vehicle.position >= 100:  # Arbitrary exit point
                    vehicle.state = "completed"
                    vehicle.exit_time = self.elapsed_time
                    logger.debug(f"Vehicle {vehicle_id} completed. Wait time: {vehicle.waiting_time:.1f}s")
        
        # Remove completed vehicles
        for vehicle_id in vehicles_to_remove:
            del self.vehicles[vehicle_id]
    
    def _update_signals(self, delta_time: float):
        """Update traffic signal states using adaptive algorithm"""
        self.signal_remaining_time -= delta_time
        
        if self.signal_remaining_time <= 0:
            # Time to change signal
            self._change_signal()
    
    def _change_signal(self):
        """Change traffic signal to next phase"""
        # Move to next phase
        self.current_phase_index = (self.current_phase_index + 1) % len(self.phase_sequence)
        next_phase = self.phase_sequence[self.current_phase_index]
        
        # Apply phase — always set both directions explicitly to prevent stale state.
        if next_phase["direction"] == "north_south":
            self.current_signal_ns = next_phase["phase"]
            # Opposing direction must be RED whenever NS is GREEN or YELLOW.
            if next_phase["phase"] in ("GREEN", "YELLOW"):
                self.current_signal_ew = "RED"
            # If NS is now RED (end of NS turn) leave EW as RED until the
            # all-red clearance phase passes and EW GREEN begins.
        elif next_phase["direction"] == "east_west":
            self.current_signal_ew = next_phase["phase"]
            # Opposing direction must be RED whenever EW is GREEN or YELLOW.
            if next_phase["phase"] in ("GREEN", "YELLOW"):
                self.current_signal_ns = "RED"
        elif next_phase["direction"] == "all":
            self.current_signal_ns = "RED"
            self.current_signal_ew = "RED"
        
        # Determine duration based on phase
        if next_phase["phase"] == "GREEN":
            # Calculate adaptive green duration
            if next_phase["direction"] == "north_south":
                vehicle_count = len(self.queue_ns)
                opposing_count = len(self.queue_ew)
                avg_wait = self._calculate_average_waiting_time(self.queue_ns)
                density = self.algorithm.calculate_traffic_density(vehicle_count)
            else:
                vehicle_count = len(self.queue_ew)
                opposing_count = len(self.queue_ns)
                avg_wait = self._calculate_average_waiting_time(self.queue_ew)
                density = self.algorithm.calculate_traffic_density(vehicle_count)
            
            duration = self.algorithm.calculate_green_duration(
                vehicle_count,
                opposing_count,
                avg_wait,
                density
            )
        elif next_phase["phase"] == "YELLOW":
            duration = self.algorithm.yellow_time
        else:  # RED or ALL RED
            duration = self.algorithm.all_red_time
        
        self.signal_remaining_time = duration
        
        # Validate safety
        if not self.algorithm.validate_signal_state(self.current_signal_ns, self.current_signal_ew):
            logger.critical("Signal conflict detected! Forcing all RED")
            self.current_signal_ns = "RED"
            self.current_signal_ew = "RED"
        
        # Record signal change
        self.signal_changes.append({
            "timestamp": self.elapsed_time,
            "direction": next_phase["direction"],
            "phase": next_phase["phase"],
            "duration": duration,
            "vehicle_count_ns": len(self.queue_ns),
            "vehicle_count_ew": len(self.queue_ew)
        })
        
        logger.info(
            f"Signal changed: NS={self.current_signal_ns}, EW={self.current_signal_ew}, "
            f"duration={duration}s"
        )
    
    def _calculate_average_waiting_time(self, queue: List[Vehicle]) -> float:
        """Calculate average waiting time for vehicles in queue"""
        if not queue:
            return 0.0
        return sum(v.waiting_time for v in queue) / len(queue)
    
    def _record_measurement(self):
        """Record current traffic metrics"""
        total_count = len(self.vehicles)
        count_ns = len(self.queue_ns) + sum(1 for v in self.vehicles.values() if v.direction == "north_south" and v.state == "moving")
        count_ew = len(self.queue_ew) + sum(1 for v in self.vehicles.values() if v.direction == "east_west" and v.state == "moving")
        
        avg_wait_ns = self._calculate_average_waiting_time(self.queue_ns)
        avg_wait_ew = self._calculate_average_waiting_time(self.queue_ew)
        avg_wait = (avg_wait_ns + avg_wait_ew) / 2 if (self.queue_ns or self.queue_ew) else 0.0
        
        max_wait = max(
            (max(v.waiting_time for v in self.queue_ns) if self.queue_ns else 0.0),
            (max(v.waiting_time for v in self.queue_ew) if self.queue_ew else 0.0)
        )
        
        density = self.algorithm.calculate_traffic_density(total_count)
        lane_occupancy = min(100.0, (total_count / 30.0) * 100)  # Assume 30 vehicle capacity
        
        flow_rate = (self.total_vehicles_completed / max(self.elapsed_time, 1)) * 60  # vehicles per minute
        
        congestion = self.algorithm.calculate_congestion_level(
            total_count,
            len(self.queue_ns) + len(self.queue_ew),
            avg_wait,
            lane_occupancy
        )
        
        measurement = {
            "elapsed_time": self.elapsed_time,
            "vehicle_count": total_count,
            "vehicle_count_ns": count_ns,
            "vehicle_count_ew": count_ew,
            "traffic_density": density,
            "lane_occupancy": lane_occupancy,
            "avg_waiting_time": avg_wait,
            "max_waiting_time": max_wait,
            "queue_length": len(self.queue_ns) + len(self.queue_ew),
            "traffic_flow_rate": flow_rate,
            "congestion_level": congestion,
            "current_signal_ns": self.current_signal_ns,
            "current_signal_ew": self.current_signal_ew,
            "signal_remaining_time": self.signal_remaining_time
        }
        
        self.measurements.append(measurement)
    
    def get_current_metrics(self) -> Dict:
        """Get current simulation metrics"""
        if self.measurements:
            return self.measurements[-1]
        else:
            return {
                "elapsed_time": self.elapsed_time,
                "vehicle_count": 0,
                "vehicle_count_ns": 0,
                "vehicle_count_ew": 0,
                "traffic_density": "LOW",
                "lane_occupancy": 0.0,
                "avg_waiting_time": 0.0,
                "max_waiting_time": 0.0,
                "queue_length": 0,
                "traffic_flow_rate": 0.0,
                "congestion_level": "LOW",
                "current_signal_ns": self.current_signal_ns,
                "current_signal_ew": self.current_signal_ew,
                "signal_remaining_time": self.signal_remaining_time
            }
    
    def get_summary(self) -> Dict:
        """Get simulation summary statistics"""
        avg_vehicle_count = sum(m["vehicle_count"] for m in self.measurements) / len(self.measurements) if self.measurements else 0
        avg_waiting_time = self.total_waiting_time / max(self.total_vehicles_completed, 1)
        max_queue = max((m["queue_length"] for m in self.measurements), default=0)
        
        return {
            "total_vehicles_spawned": self.total_vehicles_spawned,
            "total_vehicles_completed": self.total_vehicles_completed,
            "avg_vehicle_count": avg_vehicle_count,
            "avg_waiting_time": avg_waiting_time,
            "max_queue_length": max_queue,
            "signal_changes": len(self.signal_changes),
            "measurements_count": len(self.measurements)
        }
