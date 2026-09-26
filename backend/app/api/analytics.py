"""
Analytics API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Dict
from datetime import datetime, timedelta

from app.core.database import get_db
from app.models.simulation import SimulationRun
from app.models.traffic_measurement import TrafficMeasurement

router = APIRouter()


@router.get("/summary")
def get_analytics_summary(
    intersection_id: int = None,
    days: int = 7,
    db: Session = Depends(get_db)
):
    """
    Get analytics summary for the specified time period
    """
    # Filter by date range
    start_date = datetime.utcnow() - timedelta(days=days)
    
    query = db.query(SimulationRun).filter(
        SimulationRun.start_time >= start_date,
        SimulationRun.status == "completed"
    )
    
    if intersection_id:
        query = query.filter(SimulationRun.intersection_id == intersection_id)
    
    simulations = query.all()
    
    if not simulations:
        return {
            "total_simulations": 0,
            "total_vehicles": 0,
            "avg_waiting_time": 0.0,
            "avg_throughput": 0.0,
            "avg_flow_rate": 0.0
        }
    
    total_simulations = len(simulations)
    total_vehicles = sum(s.total_vehicles for s in simulations)
    avg_waiting_time = sum(s.avg_waiting_time for s in simulations) / total_simulations
    avg_throughput = sum(s.vehicle_throughput for s in simulations) / total_simulations
    avg_flow_rate = sum(s.traffic_flow_rate for s in simulations) / total_simulations
    
    return {
        "total_simulations": total_simulations,
        "total_vehicles": total_vehicles,
        "avg_waiting_time": round(avg_waiting_time, 2),
        "avg_throughput": round(avg_throughput, 2),
        "avg_flow_rate": round(avg_flow_rate, 2)
    }


@router.get("/comparison")
def compare_control_types(
    intersection_id: int = None,
    scenario_id: int = None,
    db: Session = Depends(get_db)
):
    """
    Compare fixed vs adaptive traffic control performance
    """
    # Query for fixed control simulations
    fixed_query = db.query(SimulationRun).filter(
        SimulationRun.control_type == "fixed",
        SimulationRun.status == "completed"
    )
    
    # Query for adaptive control simulations
    adaptive_query = db.query(SimulationRun).filter(
        SimulationRun.control_type == "adaptive",
        SimulationRun.status == "completed"
    )
    
    if intersection_id:
        fixed_query = fixed_query.filter(SimulationRun.intersection_id == intersection_id)
        adaptive_query = adaptive_query.filter(SimulationRun.intersection_id == intersection_id)
    
    if scenario_id:
        fixed_query = fixed_query.filter(SimulationRun.scenario_id == scenario_id)
        adaptive_query = adaptive_query.filter(SimulationRun.scenario_id == scenario_id)
    
    fixed_sims = fixed_query.all()
    adaptive_sims = adaptive_query.all()
    
    if not fixed_sims or not adaptive_sims:
        return {
            "error": "Insufficient data for comparison",
            "fixed_count": len(fixed_sims),
            "adaptive_count": len(adaptive_sims)
        }
    
    # Calculate averages for fixed control
    fixed_avg_wait = sum(s.avg_waiting_time for s in fixed_sims) / len(fixed_sims)
    fixed_avg_throughput = sum(s.vehicle_throughput for s in fixed_sims) / len(fixed_sims)
    fixed_avg_queue = sum(s.avg_queue_length for s in fixed_sims) / len(fixed_sims)
    fixed_avg_flow = sum(s.traffic_flow_rate for s in fixed_sims) / len(fixed_sims)
    
    # Calculate averages for adaptive control
    adaptive_avg_wait = sum(s.avg_waiting_time for s in adaptive_sims) / len(adaptive_sims)
    adaptive_avg_throughput = sum(s.vehicle_throughput for s in adaptive_sims) / len(adaptive_sims)
    adaptive_avg_queue = sum(s.avg_queue_length for s in adaptive_sims) / len(adaptive_sims)
    adaptive_avg_flow = sum(s.traffic_flow_rate for s in adaptive_sims) / len(adaptive_sims)
    
    # Calculate improvements (percentage)
    wait_improvement = ((fixed_avg_wait - adaptive_avg_wait) / fixed_avg_wait * 100) if fixed_avg_wait > 0 else 0
    throughput_improvement = ((adaptive_avg_throughput - fixed_avg_throughput) / fixed_avg_throughput * 100) if fixed_avg_throughput > 0 else 0
    queue_improvement = ((fixed_avg_queue - adaptive_avg_queue) / fixed_avg_queue * 100) if fixed_avg_queue > 0 else 0
    flow_improvement = ((adaptive_avg_flow - fixed_avg_flow) / fixed_avg_flow * 100) if fixed_avg_flow > 0 else 0
    
    return {
        "fixed": {
            "avg_waiting_time": round(fixed_avg_wait, 2),
            "avg_throughput": round(fixed_avg_throughput, 2),
            "avg_queue_length": round(fixed_avg_queue, 2),
            "avg_flow_rate": round(fixed_avg_flow, 2),
            "sample_size": len(fixed_sims)
        },
        "adaptive": {
            "avg_waiting_time": round(adaptive_avg_wait, 2),
            "avg_throughput": round(adaptive_avg_throughput, 2),
            "avg_queue_length": round(adaptive_avg_queue, 2),
            "avg_flow_rate": round(adaptive_avg_flow, 2),
            "sample_size": len(adaptive_sims)
        },
        "improvement": {
            "waiting_time": round(wait_improvement, 1),
            "throughput": round(throughput_improvement, 1),
            "queue_length": round(queue_improvement, 1),
            "flow_rate": round(flow_improvement, 1)
        }
    }


@router.get("/measurements/{simulation_id}")
def get_simulation_measurements(
    simulation_id: int,
    db: Session = Depends(get_db)
):
    """
    Get all measurements for a simulation
    """
    measurements = db.query(TrafficMeasurement).filter(
        TrafficMeasurement.simulation_id == simulation_id
    ).order_by(TrafficMeasurement.elapsed_time).all()
    
    if not measurements:
        raise HTTPException(status_code=404, detail="No measurements found for this simulation")
    
    return {
        "simulation_id": simulation_id,
        "total_measurements": len(measurements),
        "measurements": [
            {
                "elapsed_time": m.elapsed_time,
                "vehicle_count": m.vehicle_count,
                "traffic_density": m.traffic_density,
                "avg_waiting_time": m.avg_waiting_time,
                "queue_length": m.queue_length,
                "traffic_flow_rate": m.traffic_flow_rate,
                "congestion_level": m.congestion_level,
                "signal_ns": m.current_signal_ns,
                "signal_ew": m.current_signal_ew
            }
            for m in measurements
        ]
    }
