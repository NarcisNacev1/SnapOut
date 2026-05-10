import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report
import joblib

df = pd.read_json("data/sessions.jsonl", lines=True)

# Drop rows missing eye data (early sessions before webcam warmed up)
# and rows where face wasn't detected (unreliable eye features)
df = df.dropna(subset=["ear_score", "blink_rate"])

# Encode context as a number
context_map = {"coding": 0, "learning": 1, "browser": 2, "social_media": 3, "other": 4}
df["context_enc"] = df["context"].map(context_map).fillna(4)

FEATURES = [
    "scrolls_per_minute", "idle_seconds", "delta_scrolls",
    "delta_keys", "delta_moves", "in_scroll_burst",
    "ear_score", "blink_rate", "eyes_closed_ratio",
    "head_tilt_deg", "context_enc"
]

df = df.dropna(subset=FEATURES)

X = df[FEATURES]
y = df["label"]

print(y.value_counts())  # check class balance before proceeding

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

model = RandomForestClassifier(
    n_estimators=100,
    class_weight="balanced",  # important — your classes are imbalanced
    random_state=42
)
model.fit(X_train, y_train)

print(classification_report(y_test, model.predict(X_test)))

# Save
joblib.dump(model, "models/behavior_rf.pkl")