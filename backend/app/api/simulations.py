"""
Simulation API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from typing import List, Dict
import asyncio
import json
import logging

from app.core.database import get_db
from app.models.simulation import SimulationRun, SignalPhase
from app.models.traffic_measurement import TrafficMeasurement
from app.models.intersection import Intersection
from app.models.scenario import Scenario
from app.schemas.simulation import SimulationCreate, SimulationResponse, SimulationStart, TrafficMetrics
from app.simulation.simulation_engine import SimulationEngine

router = APIRouter()
logger = logging.getLogger(__name__)

# Active simulations registry
active_simulations: Dict[int, SimulationEngine] = {}


@router.post("/", response_model=SimulationResponse, status_code=201)
def create_simulation(
    simulation: SimulationCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new simulation
    """
    # Validate intersection exists
    intersection = db.query(Intersection).filter(Intersection.id == simulation.intersection_id).first()
    if not intersection:
        raise HTTPException(status_code=404, detail="Intersection not found")
    
    # Validate scenario exists
    scenario = db.query(Scenario).filter(Scenario.id == simulation.scenario_id).first()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    
    # Create simulation record
    db_simulation = SimulationRun(**simulation.dict())
    db_simulation.status = "created"
    db.add(db_simulation)
    db.commit()
    db.refresh(db_simulation)
    
    logger.info(f"Created simulation {db_simulation.id}")
    return db_simulation


@router.get("/", response_model=List[SimulationResponse])
def list_simulations(
    skip: int = 0,
    limit: int = 100,
    status: str = None,
    db: Session = Depends(get_db)
):
    """
    List all simulations
    """
    query = db.query(SimulationRun)
    if status:
        query = query.filter(SimulationRun.status == status)
    simulations = query.order_by(SimulationRun.start_time.desc()).offset(skip).limit(limit).all()
    return simulations


@router.get("/{simulation_id}", response_model=SimulationResponse)
def get_simulation(
    simulation_id: int,
    db: Session = Depends(get_db)
):
    """
    Get simulation by ID
    """
    simulation = db.query(SimulationRun).filter(SimulationRun.id == simulation_id).first()
    if not simulation:
        raise HTTPException(status_code=404, detail="Simulation not found")
    return simulation


@router.post("/{simulation_id}/start")
async def start_simulation(
    simulation_id: int,
    start_params: SimulationStart,
    db: Session = Depends(get_db)
):
    """
    Start a simulation
    """
    # Get simulation record
    db_simulation = db.query(SimulationRun).filter(SimulationRun.id == simulation_id).first()
    if not db_simulation:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    if db_simulation.status not in ["created", "paused"]:
        raise HTTPException(status_code=400, detail=f"Cannot start simulation in status: {db_simulation.status}")
    
    # Get scenario configuration
    scenario = db.query(Scenario).filter(Scenario.id == db_simulation.scenario_id).first()
    scenario_config = {
        "initial_vehicle_count": scenario.initial_vehicle_count,
        "vehicle_arrival_rate": scenario.vehicle_arrival_rate,
        "motorcycle_percentage": scenario.motorcycle_percentage,
        "car_percentage": scenario.car_percentage,
        "jeepney_percentage": scenario.jeepney_percentage,
        "tricycle_percentage": scenario.tricycle_percentage,
        "truck_percentage": scenario.truck_percentage,
        "pedestrian_count": scenario.pedestrian_count,
        "lane_occupancy": scenario.lane_occupancy
    }
    
    # Create or get simulation engine
    if simulation_id in active_simulations:
        engine = active_simulations[simulation_id]
        engine.resume()
    else:
        engine = SimulationEngine(
            simulation_id=simulation_id,
            intersection_id=db_simulation.intersection_id,
            scenario_config=scenario_config,
            control_type=db_simulation.control_type
        )
        active_simulations[simulation_id] = engine
        engine.simulation_speed = start_params.speed
        engine.start()
        
        # Start simulation loop in background
        asyncio.create_task(run_simulation_background(simulation_id, db_simulation.duration_seconds, db))
    
    # Update status
    db_simulation.status = "running"
    db.commit()
    
    logger.info(f"Started simulation {simulation_id}")
    return {"message": "Simulation started", "simulation_id": simulation_id}


@router.post("/{simulation_id}/pause")
def pause_simulation(
    simulation_id: int,
    db: Session = Depends(get_db)
):
    """
    Pause a simulation
    """
    db_simulation = db.query(SimulationRun).filter(SimulationRun.id == simulation_id).first()
    if not db_simulation:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    if simulation_id not in active_simulations:
        raise HTTPException(status_code=400, detail="Simulation is not running")
    
    engine = active_simulations[simulation_id]
    engine.pause()
    
    db_simulation.status = "paused"
    db.commit()
    
    logger.info(f"Paused simulation {simulation_id}")
    return {"message": "Simulation paused"}


@router.post("/{simulation_id}/reset")
def reset_simulation(
    simulation_id: int,
    db: Session = Depends(get_db)
):
    """
    Reset a simulation
    """
    db_simulation = db.query(SimulationRun).filter(SimulationRun.id == simulation_id).first()
    if not db_simulation:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    if simulation_id in active_simulations:
        engine = active_simulations[simulation_id]
        engine.stop()
        engine.reset()
        del active_simulations[simulation_id]
    
    # Clear measurements
    db.query(TrafficMeasurement).filter(TrafficMeasurement.simulation_id == simulation_id).delete()
    db.query(SignalPhase).filter(SignalPhase.simulation_id == simulation_id).delete()
    
    db_simulation.status = "created"
    db_simulation.total_vehicles = 0
    db_simulation.avg_vehicle_count = 0.0
    db_simulation.avg_waiting_time = 0.0
    db.commit()
    
    logger.info(f"Reset simulation {simulation_id}")
    return {"message": "Simulation reset"}


@router.get("/{simulation_id}/metrics")
def get_simulation_metrics(
    simulation_id: int,
    db: Session = Depends(get_db)
):
    """
    Get current simulation metrics
    """
    if simulation_id not in active_simulations:
        raise HTTPException(status_code=400, detail="Simulation is not running")
    
    engine = active_simulations[simulation_id]
    metrics = engine.get_current_metrics()
    metrics["simulation_id"] = simulation_id
    
    return metrics


@router.websocket("/{simulation_id}/ws")
async def simulation_websocket(websocket: WebSocket, simulation_id: int):
    """
    WebSocket endpoint for real-time simulation updates
    """
    await websocket.accept()
    logger.info(f"WebSocket connected for simulation {simulation_id}")
    
    try:
        while True:
            if simulation_id in active_simulations:
                engine = active_simulations[simulation_id]
                
                if engine.is_running and not engine.is_paused:
                    metrics = engine.get_current_metrics()
                    metrics["simulation_id"] = simulation_id
                    metrics["status"] = "running"
                    
                    await websocket.send_json(metrics)
                else:
                    await websocket.send_json({
                        "simulation_id": simulation_id,
                        "status": "paused" if engine.is_paused else "stopped"
                    })
            else:
                await websocket.send_json({
                    "simulation_id": simulation_id,
                    "status": "not_running"
                })
            
            await asyncio.sleep(1.0)  # Send updates every second
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for simulation {simulation_id}")
    except Exception as e:
        logger.error(f"WebSocket error for simulation {simulation_id}: {e}")


async def run_simulation_background(simulation_id: int, duration: float, db: Session):
    """
    Run simulation in background and save results
    """
    try:
        engine = active_simulations[simulation_id]
        await engine.run_simulation_loop(duration)
        
        # Save final results
        save_simulation_results(simulation_id, engine, db)
        
        # Update status
        db_simulation = db.query(SimulationRun).filter(SimulationRun.id == simulation_id).first()
        if db_simulation:
            db_simulation.status = "completed"
            db.commit()
        
        logger.info(f"Simulation {simulation_id} completed")
        
    except Exception as e:
        logger.error(f"Error running simulation {simulation_id}: {e}")
        db_simulation = db.query(SimulationRun).filter(SimulationRun.id == simulation_id).first()
        if db_simulation:
            db_simulation.status = "failed"
            db.commit()
    finally:
        # Clean up
        if simulation_id in active_simulations:
            del active_simulations[simulation_id]


def save_simulation_results(simulation_id: int, engine: SimulationEngine, db: Session):
    """
    Save simulation results to database
    """
    try:
        # Get simulation record
        db_simulation = db.query(SimulationRun).filter(SimulationRun.id == simulation_id).first()
        if not db_simulation:
            return
        
        # Get summary
        summary = engine.get_summary()
        
        # Calculate statistics
        if engine.measurements:
            avg_vehicle_count = sum(m["vehicle_count"] for m in engine.measurements) / len(engine.measurements)
            max_vehicle_count = max(m["vehicle_count"] for m in engine.measurements)
            avg_waiting_time = sum(m["avg_waiting_time"] for m in engine.measurements) / len(engine.measurements)
            max_waiting_time = max(m["max_waiting_time"] for m in engine.measurements)
            avg_queue = sum(m["queue_length"] for m in engine.measurements) / len(engine.measurements)
            max_queue = max(m["queue_length"] for m in engine.measurements)
            avg_flow = sum(m["traffic_flow_rate"] for m in engine.measurements) / len(engine.measurements)
        else:
            avg_vehicle_count = 0
            max_vehicle_count = 0
            avg_waiting_time = 0
            max_waiting_time = 0
            avg_queue = 0
            max_queue = 0
            avg_flow = 0
        
        # Update simulation record
        db_simulation.duration_seconds = engine.elapsed_time
        db_simulation.total_vehicles = summary["total_vehicles_spawned"]
        db_simulation.avg_vehicle_count = avg_vehicle_count
        db_simulation.max_vehicle_count = max_vehicle_count
        db_simulation.avg_waiting_time = avg_waiting_time
        db_simulation.max_waiting_time = max_waiting_time
        db_simulation.avg_queue_length = avg_queue
        db_simulation.max_queue_length = max_queue
        db_simulation.traffic_flow_rate = avg_flow
        db_simulation.signal_changes = summary["signal_changes"]
        db_simulation.vehicle_throughput = summary["total_vehicles_completed"]
        
        # Save measurements
        for measurement in engine.measurements:
            db_measurement = TrafficMeasurement(
                simulation_id=simulation_id,
                elapsed_time=measurement["elapsed_time"],
                vehicle_count=measurement["vehicle_count"],
                vehicle_count_ns=measurement["vehicle_count_ns"],
                vehicle_count_ew=measurement["vehicle_count_ew"],
                traffic_density=measurement["traffic_density"],
                lane_occupancy=measurement["lane_occupancy"],
                avg_waiting_time=measurement["avg_waiting_time"],
                max_waiting_time=measurement["max_waiting_time"],
                queue_length=measurement["queue_length"],
                traffic_flow_rate=measurement["traffic_flow_rate"],
                congestion_level=measurement["congestion_level"],
                current_signal_ns=measurement["current_signal_ns"],
                current_signal_ew=measurement["current_signal_ew"],
                signal_remaining_time=measurement["signal_remaining_time"]
            )
            db.add(db_measurement)
        
        # Save signal changes
        for change in engine.signal_changes:
            db_phase = SignalPhase(
                simulation_id=simulation_id,
                direction=change["direction"],
                phase=change["phase"],
                duration=change["duration"],
                vehicle_count=change["vehicle_count_ns"] + change["vehicle_count_ew"],
                waiting_vehicles=change["vehicle_count_ns"] + change["vehicle_count_ew"]
            )
            db.add(db_phase)
        
        db.commit()
        logger.info(f"Saved results for simulation {simulation_id}")
        
    except Exception as e:
        logger.error(f"Error saving simulation results: {e}")
        db.rollback()
