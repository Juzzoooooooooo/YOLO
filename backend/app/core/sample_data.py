"""
Sample data loader for demo mode
"""
import logging
from app.core.database import SessionLocal
from app.models.intersection import Intersection
from app.models.scenario import Scenario

logger = logging.getLogger(__name__)


def load_sample_data():
    """
    Load sample intersections and scenarios for Municipality of Boac
    """
    db = SessionLocal()
    
    try:
        # Check if data already exists
        if db.query(Intersection).count() > 0:
            logger.info("Sample data already exists")
            return
        
        # Create Boac intersections
        intersections = [
            Intersection(
                name="Nepomuceno/Tabi Bridge",
                location_type="bridge",
                description="One-lane bridge requiring alternating traffic flow",
                num_lanes_ns=1,
                num_lanes_ew=1,
                has_traffic_signal=True,
                is_active=True
            ),
            Intersection(
                name="Crossroad 1 – Paula Lim",
                location_type="crossroad",
                description="Major crossroad at Paula Lim area",
                num_lanes_ns=2,
                num_lanes_ew=2,
                has_traffic_signal=True,
                is_active=True
            ),
            Intersection(
                name="Crossroad 2 – Dalagita Hair Salon",
                location_type="crossroad",
                description="Crossroad near Dalagita Hair Salon",
                num_lanes_ns=1,
                num_lanes_ew=2,
                has_traffic_signal=True,
                is_active=True
            ),
            Intersection(
                name="Crossroad 3 – Blue/Cream Building",
                location_type="crossroad",
                description="Crossroad at Blue/Cream Building",
                num_lanes_ns=2,
                num_lanes_ew=1,
                has_traffic_signal=True,
                is_active=True
            )
        ]
        
        for intersection in intersections:
            db.add(intersection)
        
        # Create traffic scenarios
        scenarios = [
            Scenario(
                name="Low Traffic",
                description="Light traffic conditions, typical early morning or late evening",
                density_level="LOW",
                initial_vehicle_count=3,
                vehicle_arrival_rate=3.0,
                motorcycle_percentage=35.0,
                car_percentage=40.0,
                jeepney_percentage=15.0,
                tricycle_percentage=8.0,
                truck_percentage=2.0,
                pedestrian_count=5,
                lane_occupancy=20.0,
                is_preset=1
            ),
            Scenario(
                name="Moderate Traffic",
                description="Normal traffic conditions during regular hours",
                density_level="MODERATE",
                initial_vehicle_count=8,
                vehicle_arrival_rate=6.0,
                motorcycle_percentage=30.0,
                car_percentage=35.0,
                jeepney_percentage=20.0,
                tricycle_percentage=10.0,
                truck_percentage=5.0,
                pedestrian_count=10,
                lane_occupancy=45.0,
                is_preset=1
            ),
            Scenario(
                name="High Traffic",
                description="Heavy traffic conditions during busy hours",
                density_level="HIGH",
                initial_vehicle_count=15,
                vehicle_arrival_rate=10.0,
                motorcycle_percentage=25.0,
                car_percentage=35.0,
                jeepney_percentage=25.0,
                tricycle_percentage=10.0,
                truck_percentage=5.0,
                pedestrian_count=20,
                lane_occupancy=70.0,
                is_preset=1
            ),
            Scenario(
                name="Very High Traffic",
                description="Very heavy traffic, significant congestion",
                density_level="VERY_HIGH",
                initial_vehicle_count=25,
                vehicle_arrival_rate=15.0,
                motorcycle_percentage=20.0,
                car_percentage=40.0,
                jeepney_percentage=25.0,
                tricycle_percentage=10.0,
                truck_percentage=5.0,
                pedestrian_count=30,
                lane_occupancy=85.0,
                is_preset=1
            ),
            Scenario(
                name="Peak Hour",
                description="Peak hour traffic, maximum congestion",
                density_level="VERY_HIGH",
                initial_vehicle_count=30,
                vehicle_arrival_rate=20.0,
                motorcycle_percentage=30.0,
                car_percentage=30.0,
                jeepney_percentage=25.0,
                tricycle_percentage=12.0,
                truck_percentage=3.0,
                pedestrian_count=40,
                lane_occupancy=95.0,
                is_preset=1
            ),
            Scenario(
                name="Custom",
                description="Custom scenario - user configured",
                density_level="MODERATE",
                initial_vehicle_count=10,
                vehicle_arrival_rate=8.0,
                motorcycle_percentage=25.0,
                car_percentage=40.0,
                jeepney_percentage=20.0,
                tricycle_percentage=10.0,
                truck_percentage=5.0,
                pedestrian_count=15,
                lane_occupancy=50.0,
                is_preset=0
            )
        ]
        
        for scenario in scenarios:
            db.add(scenario)
        
        db.commit()
        logger.info(f"Loaded {len(intersections)} intersections and {len(scenarios)} scenarios")
        
    except Exception as e:
        logger.error(f"Error loading sample data: {e}")
        db.rollback()
    finally:
        db.close()
