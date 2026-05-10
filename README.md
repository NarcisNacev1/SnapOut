# Snap Out 👁️

> *“We’re not scrolling to find something. We’re scrolling to feel something — and feeling nothing is the point.”*

Snap Out is a real-time desktop behavior monitor that detects **doomscrolling**, **mindless browsing**, and **drowsiness** using:

* Mouse + keyboard activity
* Scroll pattern analysis
* Eye tracking from your webcam
* Active app / window context
* Rule-based behavior classification
* Optional machine learning classification

When sustained doomscrolling is detected, Snap Out interrupts you with a desktop alert before you lose another hour to the feed.

---

# Features

* 📜 Real-time scroll tracking
* 👁️ Webcam-based drowsiness detection
* 🧠 Context-aware behavior classification
* ⚡ Fast-scroll / burst detection
* 💻 Active app detection (YouTube, TikTok, VS Code, ChatGPT, etc.)
* 🔔 Desktop alerts for doomscrolling
* 📊 Automatic session logging
* 🤖 Random Forest ML model support
* 🧩 Modular architecture for experimentation

---

# Detection Pipeline

```text
Webcam → Eye Tracker ─────────────┐
Mouse + Keyboard → Scroll Tracker ├──→ Behavior Engine ──→ Alerts
Active Window → Context Analyzer ┘            │
                                               ▼
                                       sessions.jsonl
                                               │
                                               ▼
                                          ML Training
```

Every few seconds Snap Out samples your behavior and classifies it as:

* `doomscrolling`
* `focused_work`
* `casual_browsing`
* `fast_scrolling`
* `drowsy`
* `away_from_keyboard`

---

# How Doomscrolling Detection Works

Snap Out does **not** simply trigger on scrolling.

It combines multiple behavioral signals:

| Signal             | Meaning                            |
| ------------------ | ---------------------------------- |
| Scroll speed (SPM) | Slow repetitive scrolling          |
| Delta scrolls      | Small feed-like movement           |
| Typing activity    | Low typing = passive consumption   |
| Mouse movement     | Low movement = zoned out           |
| Idle presence      | User is present but disengaged     |
| Eye signals        | Heavy eyelids / abnormal blinking  |
| Active app         | Social media vs coding vs learning |

---

# Context-Aware Classification

Different apps use different thresholds.

## Social Media

Examples:

* YouTube
* TikTok
* Instagram
* Reddit

Very aggressive detection.

---

## Learning / Research

Examples:

* ChatGPT
* Claude
* Notion
* Documentation

More forgiving because reading is expected.

---

## Coding

Examples:

* VS Code
* PyCharm
* Cursor

Almost never flags doomscrolling.

---

# Drowsiness Detection

Snap Out continuously estimates eye fatigue using:

* Eye Aspect Ratio (EAR)
* Blink rate
* Eyes-closed ratio
* Head tilt
* Face presence

A user can be marked as `drowsy` even without scrolling.

## Drowsy Signals

* EAR < 0.20
* Eyes closed > 30% of recent frames
* Blink rate unusually low or high

---

# Fast Scroll Detection

Large aggressive scroll bursts are classified separately as:

```text
fast_scrolling
```

This prevents intentional navigation from being mistaken as doomscrolling.

Example:

* Skipping through a long document
* Fast YouTube comment scanning
* Rapid browsing

---

# Project Structure

```text
SnapOut/
├── main.py
│
├── tracker/
│   ├── behavior.py
│   ├── scroll_tracker.py
│   ├── drowsiness_tracker.py
│   ├── context.py
│   └── session_manager.py
│
├── alerts/
│   └── notifier.py
│
├── ml/
│   └── behavior_rf.py
│
├── models/
│   └── face_landmarker.task
│
├── data/
│   └── sessions.jsonl
│
├── requirements.txt
└── README.md
```

---

# Example Output

```text
[       doomscrolling]  spm= 10  Δscroll= 1  Δkeys=0  idle=3.2s  EAR=0.31 blinks=6bpm

[      fast_scrolling]  spm=135  Δscroll=53  Δkeys=0  idle=0.1s 🔴BURST

[               drowsy]  spm=  0  Δscroll= 0  Δkeys=0  idle=5.0s  EAR=0.18 blinks=4bpm
```

---

# Installation

## Requirements

* Python 3.10+
* Webcam
* Windows (currently)

---

## Clone Repository

```bash
git clone https://github.com/yourusername/snapout.git
cd snapout
```

---

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Run

```bash
python main.py
```

The MediaPipe face landmark model downloads automatically on first launch.

---

# Dependencies

```text
mediapipe
opencv-python
pynput
pywin32
psutil
scikit-learn
joblib
numpy
```

---

# Machine Learning Support

Snap Out logs all sessions into:

```text
data/sessions.jsonl
```

You can later train a model using your real behavior patterns.

## Train Model

```bash
python ml/behavior_rf.py
```

This creates:

```text
models/behavior_rf.pkl
```

The app automatically loads it on startup if present.

---

# Why This Exists

Most doomscrolling blockers rely on:

* timers
* app limits
* website blockers

Snap Out instead tries to understand:

> “What is the user actually doing right now?”

The goal is behavioral awareness — not hard blocking.

---

# Future Improvements

* 🌐 Browser extension for real URL tracking
* 📈 Session analytics dashboard
* 🧠 Better ML classifier
* 🍎 macOS support
* 🐧 Linux support
* 📱 Mobile companion app
* 💤 Better fatigue modeling
* 🔊 Voice interventions

---

# Built With

* [MediaPipe](https://developers.google.com/mediapipe?utm_source=chatgpt.com)
* [OpenCV](https://opencv.org?utm_source=chatgpt.com)
* [pynput](https://pynput.readthedocs.io?utm_source=chatgpt.com)
* [scikit-learn](https://scikit-learn.org?utm_source=chatgpt.com)
* [pywin32](https://github.com/mhammond/pywin32?utm_source=chatgpt.com)

---

# License

MIT License

Use it, modify it, break it, improve it.
