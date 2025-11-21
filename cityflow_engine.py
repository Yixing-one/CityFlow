from threading import Lock

import cityflow

_engine = None
engine_lock = Lock()
_config_file = ""

def get_engine():
    global _engine, _config_file
    if _engine is None:
        _engine = cityflow.Engine(config_file=_config_file)
    return _engine

def reset_engine():
    global _engine
    with engine_lock:
        _engine = cityflow.Engine("config.json")
        return _engine

# One-time set config file
def set_config(config_file: str):
    global _config_file
    if _config_file == "":
        _config_file = config_file
