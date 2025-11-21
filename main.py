import argparse
import json
import sys
import time
from threading import Thread, Lock

from fastapi import FastAPI, HTTPException

import cityflow
from .cityflow_engine import get_engine, set_config, engine_lock
from .hooks import *



def main_loop(step_interval=1.0):
    """
    step_interval: seconds between engine.next_step()
    """
    engine = get_engine()
    i = 0
    try:
        while True:
            with engine_lock:
                engine.next_step()
            time.sleep(step_interval)
            print("Step" + str(i))
            i += 1
    except Exception as e:
        print(e)


def load_config(path: str):
    with open(path, "r") as f:
        config = json.load(f)
    return config



config = load_config("args.json")
step_interval = config.get("steps_interval", 3600)
config_file = config.get("config_file", "./examples/config.json")

set_config(config_file=config_file)

app = FastAPI(title="CityFlow API", version="1.0.0")

@app.on_event("startup")
def start_sim():
    thread = Thread(
        target=main_loop, kwargs={"step_interval": step_interval}, daemon=True
    ).start()

@app.get("/api/v1/snapshots/latest", response_model=Dict)
async def get_latest_snapshot():
    return hook_get_latest_snapshot()

@app.post(
    "/api/v1/intersections/{intersection_id}/plan", response_model=ApplyPlanResponse
)
async def apply_plan(intersection_id: str, req: ApplyPlanRequest):
    return hook_apply_plan(intersection_id=intersection_id, phase_id=req.phase_id)
