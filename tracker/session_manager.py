import json
import os
from datetime import datetime

from tracker.behavior import classify_behavior

DATA_PATH = "data/sessions.jsonl"


def save_session(data: dict):
    label = classify_behavior(data)

    session_data = {
        "label":            label,
        "timestamp":        str(datetime.now()),

        # Rate & context features
        "scrolls_per_minute": data["scrolls_per_minute"],
        "idle_seconds":       data["idle_seconds"],
        "elapsed_minutes":    data["elapsed_minutes"],

        # Delta features (most useful for ML)
        "delta_scrolls":      data["delta_scrolls"],
        "delta_keys":         data["delta_keys"],
        "delta_moves":        data["delta_moves"],

        # Burst flag
        "in_scroll_burst":    data["in_scroll_burst"],

        # Cumulative (context / sanity checks)
        "scroll_count":       data["scroll_count"],
        "key_presses":        data["key_presses"],
        "mouse_moves":        data["mouse_moves"],

        "app_name": data.get("app_name", "unknown"),
        "context": data.get("context", "other"),
    }

    os.makedirs("data", exist_ok=True)
    with open(DATA_PATH, "a") as f:
        f.write(json.dumps(session_data) + "\n")

    return label  # return so main.py can use it without re-classifying