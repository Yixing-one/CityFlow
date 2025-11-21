#!/usr/bin/env python3
"""
Standalone script to extract per-road vehicle counts and save them to JSON.

This variant lives in script/ and will try to import TestAPI defaults
from script.test_api. If not found, it falls back to the original test
module or default values.
"""
import argparse
import json
import os
import sys
import time
import cityflow


def aggregate_by_road_from_lanes(lane_counts):
    """Heuristic aggregator: lane id prefix -> road id"""
    road_counts = {}
    for lane_id, cnt in lane_counts.items():
        # Simple heuristic: assume lane ids like "<road>_<something>"
        road_id = lane_id.split('_')[0]
        road_counts[road_id] = road_counts.get(road_id, 0) + int(cnt)
    return road_counts


def run_extraction(config_file, steps, out_path, thread_num=1, step_delay=0.0):
    eng = cityflow.Engine(config_file=config_file, thread_num=thread_num)
    results = []
    last_write_time = time.time()
    write_interval = 10  # seconds

    for step in range(steps):
        eng.next_step()
        t = eng.get_current_time() if hasattr(eng, "get_current_time") else None

        # Get all the vehicle data
        lane_vehicle_count = eng.get_lane_vehicle_count()
        lane_waiting_vehicle_count = eng.get_lane_waiting_vehicle_count()
        lane_vehicles = eng.get_lane_vehicles()
        vehicle_speed = eng.get_vehicle_speed()
        vehicle_distance = eng.get_vehicle_distance()
        
        running_vehicles = eng.get_vehicles()
        all_vehicles = eng.get_vehicles(include_waiting=True)
        running_count = len(running_vehicles)
        total_count = len(all_vehicles)
        vehicle_count = eng.get_vehicle_count()

        # Prefer a direct API if available for road counts
        if hasattr(eng, "get_road_vehicle_count"):
            try:
                road_counts = eng.get_road_vehicle_count()
            except Exception:
                # If the method exists but fails, fallback to lanes
                road_counts = aggregate_by_road_from_lanes(lane_vehicle_count)
        else:
            road_counts = aggregate_by_road_from_lanes(lane_vehicle_count)

        # Store all data in results
        step_data = {
            "time": t,
            "step": step + 1,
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

        #data is appended to result list when for every 360 steps
        if((step + 1) % 3600== 0):
            results.append(step_data)

        # Check if it's time to write to file
        current_time = time.time()
        if current_time - last_write_time >= write_interval:
            # Ensure output directory exists
            out_dir = os.path.dirname(os.path.abspath(out_path)) or "."
            if not os.path.exists(out_dir):
                os.makedirs(out_dir)
            
            # Write current results to JSON file
            with open(out_path, 'w') as f:
                json.dump(results, f, indent=2)
            
            print("DEBUG: Intermediate results written to {} at step {} ({} steps collected)".format(
                out_path, step + 1, len(results)))
            last_write_time = current_time

        if step_delay:
            time.sleep(step_delay)

    # Final write to ensure all data is saved
    out_dir = os.path.dirname(os.path.abspath(out_path)) or "."
    if not os.path.exists(out_dir):
        os.makedirs(out_dir)
    
    with open(out_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print("DEBUG: Final results written to {} ({} total steps)".format(out_path, len(results)))

    # Clean up engine explicitly
    try:
        del eng
    except Exception:
        pass

    return out_path


def main(argv):
    parser = argparse.ArgumentParser(description="Extract per-road vehicle counts from CityFlow simulation.")
    parser.add_argument("--config", "-c", default="traffic_info.json", help="Path to CityFlow config.json")
    parser.add_argument("--steps", "-s", type=int, default=3600, help="Number of simulation steps to run")
    parser.add_argument("--out", "-o", default="road_counts.json", help="Output JSON filename")
    parser.add_argument("--thread-num", type=int, default=1, help="Engine thread number")
    parser.add_argument("--step-delay", type=float, default=0.0, help="Optional delay (s) between steps")
    parser.add_argument("--write-interval", type=float, default=10.0, help="Interval in seconds to write to JSON file")
    args = parser.parse_args(argv)

    out = run_extraction(
        config_file=args.config, 
        steps=args.steps, 
        out_path=args.out, 
        thread_num=args.thread_num, 
        step_delay=args.step_delay
    )
    print("DEBUG: Extraction completed successfully")


if __name__ == "__main__":
    main(sys.argv[1:])