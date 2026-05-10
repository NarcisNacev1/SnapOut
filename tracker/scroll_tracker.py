from pynput import mouse, keyboard
import time
from collections import deque

from tracker.context import get_active_app, classify_context
from tracker.drowsiness_tracker import get_eye_data

scroll_count = 0
key_count = 0
mouse_moves = 0

start_time = time.time()
last_activity_time = time.time()

scroll_events = deque(maxlen=300)

_prev_snapshot = {
    "scroll_count": 0,
    "key_presses": 0,
    "mouse_moves": 0
}


def update_activity():
    global last_activity_time
    last_activity_time = time.time()


def on_scroll(x, y, dx, dy):
    global scroll_count
    scroll_count += 1
    scroll_events.append(time.time())
    update_activity()


def on_key_press(key):
    global key_count
    key_count += 1
    update_activity()


def on_move(x, y):
    global mouse_moves
    mouse_moves += 1
    update_activity()


mouse_listener = mouse.Listener(on_scroll=on_scroll, on_move=on_move)
keyboard_listener = keyboard.Listener(on_press=on_key_press)

mouse_listener.start()
keyboard_listener.start()


def calculate_spm():
    now = time.time()
    return sum(1 for t in scroll_events if now - t <= 60)


def detect_burst():
    now = time.time()
    recent = sum(1 for t in scroll_events if now - t <= 10)
    return recent > 40


def get_idle():
    return round(time.time() - last_activity_time, 2)


def get_session_data():
    global _prev_snapshot

    elapsed_minutes = (time.time() - start_time) / 60

    app = get_active_app()
    context = classify_context(app)

    data = {
        "scroll_count": scroll_count,
        "key_presses": key_count,
        "mouse_moves": mouse_moves,
        "scrolls_per_minute": calculate_spm(),
        "idle_seconds": get_idle(),
        "elapsed_minutes": round(elapsed_minutes, 2),

        "delta_scrolls": scroll_count - _prev_snapshot["scroll_count"],
        "delta_keys": key_count - _prev_snapshot["key_presses"],
        "delta_moves": mouse_moves - _prev_snapshot["mouse_moves"],

        "in_scroll_burst": detect_burst(),

        "app_name": app,
        "context": context,
    }

    eye = get_eye_data()
    data.update(eye)

    _prev_snapshot = {
        "scroll_count": scroll_count,
        "key_presses": key_count,
        "mouse_moves": mouse_moves
    }

    return data