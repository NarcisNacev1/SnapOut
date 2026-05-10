"""
tracker/drowsiness_tracker.py

Runs in a background thread. Reads webcam frames, detects facial landmarks
via MediaPipe FaceLandmarker, computes EAR (Eye Aspect Ratio) and head tilt,
and writes results into a shared dict that get_session_data() picks up.

EAR reference:
  Soukupová & Čech (2016) — Real-Time Eye Blink Detection Using Facial Landmarks
  Eyes open  → EAR ≈ 0.30
  Eyes closed → EAR ≈ 0.0–0.15
  Drowsy threshold: EAR < 0.22 sustained
"""

import threading
import time
import math
import os
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

# ── Model setup ───────────────────────────────────────────────────────────────
MODEL_PATH = "models/face_landmarker.task"
MODEL_URL  = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
)

# MediaPipe Face Mesh landmark indices for EAR (6-point method per eye)
# Each list: [outer, top1, top2, inner, bot2, bot1]
LEFT_EYE  = [362, 385, 387, 263, 373, 380]
RIGHT_EYE = [33,  160, 158, 133, 153, 144]

# Head pose: nose tip + chin + left/right temple
NOSE_TIP = 1
CHIN     = 152
L_TEMPLE = 234
R_TEMPLE = 454

# ── Shared state (written by bg thread, read by get_session_data) ─────────────
_state = {
    "ear_score":          None,   # float 0.0–0.40 (avg of both eyes)
    "blink_rate":         None,   # blinks per minute in last 60s window
    "eyes_closed_ratio":  None,   # fraction of frames with EAR < threshold
    "head_tilt_deg":      None,   # degrees off horizontal (|roll|)
    "face_detected":      False,
}
_state_lock = threading.Lock()

# ── Internal tracking vars ────────────────────────────────────────────────────
_EAR_CLOSE_THRESH   = 0.22    # below this = eyes closed
_BLINK_MIN_FRAMES   = 2       # blink must be this many frames to count
_SAMPLE_WINDOW_SECS = 60      # rolling window for blink rate

_blink_timestamps: list[float] = []   # timestamps of confirmed blinks
_ear_history:      list[float] = []   # EAR values for closed_ratio
_was_closed:       bool        = False
_closed_run:       int         = 0    # consecutive closed frames
_HISTORY_MAXLEN    = 150              # ~30s at 5fps


def _download_model():
    """Download face_landmarker.task on first run (~3MB, one-time)."""
    if os.path.exists(MODEL_PATH):
        return
    os.makedirs("models", exist_ok=True)
    print(f"[drowsiness] Downloading face landmark model (~3MB, one time)...")
    urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    print("[drowsiness] Model downloaded.")


def _euclidean(p1, p2) -> float:
    return math.sqrt((p1.x - p2.x) ** 2 + (p1.y - p2.y) ** 2)


def _compute_ear(landmarks, eye_indices) -> float:
    """
    EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
    where p1..p6 are the 6 eye landmarks in order.
    """
    p = [landmarks[i] for i in eye_indices]
    vertical1 = _euclidean(p[1], p[5])
    vertical2 = _euclidean(p[2], p[4])
    horizontal = _euclidean(p[0], p[3])
    if horizontal < 1e-6:
        return 0.0
    return (vertical1 + vertical2) / (2.0 * horizontal)


def _compute_head_tilt(landmarks) -> float:
    """
    Roll angle in degrees: angle of the line between left and right temple
    relative to horizontal. 0° = level head, positive = tilted right.
    """
    l = landmarks[L_TEMPLE]
    r = landmarks[R_TEMPLE]
    dx = r.x - l.x
    dy = r.y - l.y
    angle_rad = math.atan2(dy, dx)
    return abs(math.degrees(angle_rad))


def _process_frame(landmarks_list):
    global _was_closed, _closed_run

    now = time.time()

    if not landmarks_list:
        with _state_lock:
            _state["face_detected"] = False
        return

    lm = landmarks_list[0].landmark  # first face

    left_ear  = _compute_ear(lm, LEFT_EYE)
    right_ear = _compute_ear(lm, RIGHT_EYE)
    ear       = (left_ear + right_ear) / 2.0
    tilt      = _compute_head_tilt(lm)

    # Rolling EAR history for closed_ratio
    _ear_history.append(ear)
    if len(_ear_history) > _HISTORY_MAXLEN:
        _ear_history.pop(0)

    closed_ratio = sum(1 for e in _ear_history if e < _EAR_CLOSE_THRESH) / len(_ear_history)

    # Blink detection: eyes must close then reopen
    if ear < _EAR_CLOSE_THRESH:
        _closed_run += 1
        _was_closed = True
    else:
        if _was_closed and _closed_run >= _BLINK_MIN_FRAMES:
            _blink_timestamps.append(now)
        _was_closed = False
        _closed_run = 0

    # Prune old blink timestamps outside rolling window
    cutoff = now - _SAMPLE_WINDOW_SECS
    while _blink_timestamps and _blink_timestamps[0] < cutoff:
        _blink_timestamps.pop(0)

    # Blinks per minute: scale count to 60s window
    elapsed_in_window = min(now - (_blink_timestamps[0] if _blink_timestamps else now), _SAMPLE_WINDOW_SECS)
    if elapsed_in_window > 5:
        blink_rate = len(_blink_timestamps) * (60.0 / elapsed_in_window)
    else:
        blink_rate = None  # not enough data yet

    with _state_lock:
        _state.update({
            "ear_score":         round(ear, 4),
            "blink_rate":        round(blink_rate, 1) if blink_rate is not None else None,
            "eyes_closed_ratio": round(closed_ratio, 3),
            "head_tilt_deg":     round(tilt, 1),
            "face_detected":     True,
        })


def _run_loop():
    """Background thread: captures webcam frames and processes them."""
    _download_model()

    base_options = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
    options = mp_vision.FaceLandmarkerOptions(
        base_options=base_options,
        running_mode=mp_vision.RunningMode.IMAGE,
        num_faces=1,
        min_face_detection_confidence=0.5,
        min_face_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[drowsiness] WARNING: Could not open webcam. Eye tracking disabled.")
        return

    print("[drowsiness] Webcam opened. Eye tracking active.")

    with mp_vision.FaceLandmarker.create_from_options(options) as landmarker:
        while True:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.5)
                continue

            # Convert BGR (OpenCV) → RGB (MediaPipe)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

            result = landmarker.detect(mp_image)

            # result.face_landmarks is a list of NormalizedLandmarkList
            # We pass it as a list of objects with .landmark attribute
            class _FaceWrapper:
                def __init__(self, lm_list):
                    self.landmark = lm_list

            wrapped = [_FaceWrapper(lm) for lm in result.face_landmarks]
            _process_frame(wrapped)

            # ~5fps is enough; keeps CPU usage low
            time.sleep(0.2)

    cap.release()


def get_eye_data() -> dict:
    """Called by scroll_tracker.get_session_data() to merge eye features."""
    with _state_lock:
        return dict(_state)


def start():
    """Start the background eye tracking thread. Call once at startup."""
    t = threading.Thread(target=_run_loop, daemon=True, name="drowsiness-tracker")
    t.start()
    return t