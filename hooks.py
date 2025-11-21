from .cityflow_engine import get_engine, engine_lock
from .helpers import *
from .models import *


def hook_get_latest_snapshot() -> Dict:
    with engine_lock:
        engine = get_engine()
        t = engine.get_current_time() if hasattr(engine, "get_current_time") else None

        # Get all the vehicle data
        lane_vehicle_count = engine.get_lane_vehicle_count()
        lane_waiting_vehicle_count = engine.get_lane_waiting_vehicle_count()
        lane_vehicles = engine.get_lane_vehicles()
        vehicle_speed = engine.get_vehicle_speed()
        vehicle_distance = engine.get_vehicle_distance()
        
        running_vehicles = engine.get_vehicles()
        all_vehicles = engine.get_vehicles(include_waiting=True)
        running_count = len(running_vehicles)
        total_count = len(all_vehicles)
        vehicle_count = engine.get_vehicle_count()

        # Prefer a direct API if available for road counts
        if hasattr(engine, "get_road_vehicle_count"):
            try:
                road_counts = engine.get_road_vehicle_count()
            except Exception:
                # If the method exists but fails, fallback to lanes
                road_counts = aggregate_by_road_from_lanes(lane_vehicle_count)
        else:
            road_counts = aggregate_by_road_from_lanes(lane_vehicle_count)

        # Store all data in results
        results = {
            "time": t,
            "road_counts": road_counts,
            "lane_vehicle_count": lane_vehicle_count,
            "lane_waiting_vehicle_count": lane_waiting_vehicle_count,
            "lane_vehicles": lane_vehicles,
            # "vehicle_speed": vehicle_speed,
            # "vehicle_distance": vehicle_distance,
            "running_vehicles": running_vehicles,
            "all_vehicles": all_vehicles,
            "running_count": running_count,
            "total_count": total_count,
            "vehicle_count": vehicle_count
        }
        return results


def hook_apply_plan(intersection_id: str, phase_id: str) -> ApplyPlanResponse:
    """
    This should:
    - validate phase_id
    - call CityFlow to set phase plan
    - return the previous plan ID

    Return previous plan id.
    """
    try:
        with engine_lock:
            get_engine.set_tl_phase(intersection_id, phase_id)
        return {
            "intersection_id": intersection_id,
            "phase_id": phase_id,
            "success": True
        }
    except Exception as e:
        return {
            "intersection_id": intersection_id,
            "phase_id": phase_id,
            "success": False
        }


