import joblib
import numpy as np

_model = None

def _load_model():
    global _model
    try:
        _model = joblib.load("models/behavior_rf.pkl")
    except FileNotFoundError:
        pass

_load_model()


def _classify_rules(data: dict) -> str:
    """Original rule-based classifier."""
    idle          = data["idle_seconds"]
    spm           = data["scrolls_per_minute"]
    elapsed       = data["elapsed_minutes"]
    delta_keys    = data["delta_keys"]
    delta_scrolls = data["delta_scrolls"]
    delta_moves   = data["delta_moves"]
    burst         = data.get("in_scroll_burst", False)
    context       = data.get("context", "other")

    ear          = data.get("ear_score")
    blink_rate   = data.get("blink_rate")
    closed_ratio = data.get("eyes_closed_ratio")
    face_det     = data.get("face_detected", False)

    if idle > 60:
        return "away_from_keyboard"

    if burst or spm > 80:
        return "fast_scrolling"

    if face_det and ear is not None and elapsed > 1.0 and idle < 30:
        low_ear        = ear < 0.20
        high_closed    = closed_ratio is not None and closed_ratio > 0.30
        abnormal_blink = blink_rate is not None and (blink_rate < 6 or blink_rate > 18)
        if sum([low_ear, high_closed, abnormal_blink]) >= 2:
            return "drowsy"

    actually_scrolling = spm >= 5 or delta_scrolls >= 2
    if not actually_scrolling:
        if delta_moves > 50 or delta_keys > 2:
            return "focused_work"
        return "casual_browsing"

    DOOM_THRESHOLD = {
        "social_media": 3,
        "browser":      4,
        "learning":     5,
        "coding":       6,
        "other":        4,
    }.get(context, 4)

    soft_drowsy = False
    if face_det and ear is not None and context in ("social_media", "browser"):
        soft_drowsy = ear < 0.22 or (closed_ratio is not None and closed_ratio > 0.20)

    slow_scroll  = 5 <= spm <= 50
    trickle      = 0 < delta_scrolls <= 10
    no_typing    = delta_keys < 3
    not_working  = delta_moves < 150 and delta_keys < 3
    present      = idle < 20
    active_mouse = delta_moves > 200 and delta_keys > 5

    if active_mouse:
        return "focused_work"

    scroll_score = sum([slow_scroll, trickle, no_typing, not_working, present])

    if scroll_score >= DOOM_THRESHOLD or (scroll_score >= DOOM_THRESHOLD - 1 and soft_drowsy):
        return "doomscrolling"

    if spm > 5 or delta_scrolls >= 2:
        return "casual_browsing"

    return "focused_work"


def classify_behavior(data: dict) -> str:
    """ML classifier with rule-based fallback."""
    if _model is None:
        return _classify_rules(data)

    context_map = {"coding": 0, "learning": 1, "browser": 2, "social_media": 3, "other": 4}

    features = [[
        data["scrolls_per_minute"],
        data["idle_seconds"],
        data["delta_scrolls"],
        data["delta_keys"],
        data["delta_moves"],
        int(data.get("in_scroll_burst", False)),
        data.get("ear_score") or 0.35,
        data.get("blink_rate") or 15.0,
        data.get("eyes_closed_ratio") or 0.05,
        data.get("head_tilt_deg") or 3.0,
        context_map.get(data.get("context", "other"), 4)
    ]]

    return _model.predict(features)[0]