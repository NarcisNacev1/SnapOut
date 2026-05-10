"""
Snap Out — doomscrolling + drowsiness detector
"""
import time

from tracker.drowsiness_tracker import start as start_eye_tracker
from tracker.scroll_tracker import get_session_data
from tracker.behavior import classify_behavior
from tracker.session_manager import save_session
from alerts.notifier import show_alert

# ── Config ────────────────────────────────────────────────────────────────────
SAMPLE_INTERVAL = 5
CONFIRM_HITS    = 3
ALERT_COOLDOWN  = 120
# ─────────────────────────────────────────────────────────────────────────────

consecutive_hits = 0
last_alert_time  = 0.0


def _format_eye(data: dict) -> str:
    if not data.get("face_detected"):
        return "no face"
    ear = data.get("ear_score")
    br  = data.get("blink_rate")
    ear_str = f"{ear:.2f}" if ear is not None else "?"
    br_str  = f"{br:.0f}bpm" if br  is not None else "?"
    return f"EAR={ear_str} blinks={br_str}"


def main():
    global consecutive_hits, last_alert_time

    start_eye_tracker()
    time.sleep(2)

    print("Snap Out is running... (Ctrl+C to stop)")
    print(f"Sampling every {SAMPLE_INTERVAL}s | Alert after {CONFIRM_HITS} hits\n")

    while True:
        data  = get_session_data()
        label = classify_behavior(data)

        doom_signal = 1 if label == "doomscrolling" else 0
        if doom_signal:
            consecutive_hits += 1
        else:
            consecutive_hits = max(0, consecutive_hits - 1)

        burst_flag = " 🔴BURST" if data["in_scroll_burst"] else ""
        print(
            f"[{label:>20}]  "
            f"spm={data['scrolls_per_minute']:>3}  "
            f"Δscroll={data['delta_scrolls']:>3}  "
            f"Δkeys={data['delta_keys']:>2}  "
            f"idle={data['idle_seconds']:>5.1f}s  "
            f"{_format_eye(data)}"
            f"{burst_flag}"
        )

        now = time.time()
        drowsy = label == "drowsy"

        should_alert = (
            consecutive_hits >= CONFIRM_HITS
            and (now - last_alert_time) > ALERT_COOLDOWN
        ) or drowsy

        if should_alert:
            if drowsy:
                show_alert("You look drowsy. Take a short break.")
            else:
                show_alert("Stop doomscrolling. Take a break.")
            last_alert_time  = now
            consecutive_hits = 0

        save_session(data)
        time.sleep(SAMPLE_INTERVAL)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSnap Out stopped. Data saved to data/sessions.jsonl")