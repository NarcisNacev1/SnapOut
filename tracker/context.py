import win32gui
import win32process
import psutil

SOCIAL_TITLES = ["youtube", "tiktok", "instagram", "twitter", "x.com",
                 "facebook", "reddit", "snapchat", "twitch"]
LEARNING_TITLES = ["claude", "chatgpt", "notion", "obsidian", "docs.google",
                   "wikipedia", "stackoverflow", "github"]

def get_active_window_title():
    try:
        return win32gui.GetWindowText(win32gui.GetForegroundWindow()).lower()
    except Exception:
        return ""

def get_active_app():
    try:
        window = win32gui.GetForegroundWindow()
        _, pid = win32process.GetWindowThreadProcessId(window)
        return psutil.Process(pid).name().lower()
    except Exception:
        return "unknown"

def classify_context(app_name: str) -> str:
    app_name = (app_name or "").lower()
    title = get_active_window_title()          # ← window title for tab detection

    is_browser = any(x in app_name for x in ["chrome", "edge", "firefox"])

    if is_browser:
        # Check tab title before defaulting to generic "browser"
        if any(x in title for x in SOCIAL_TITLES):
            return "social_media"
        if any(x in title for x in LEARNING_TITLES):
            return "learning"
        return "browser"

    if any(x in app_name for x in ["instagram", "tiktok", "snapchat"]):
        return "social_media"

    if any(x in app_name for x in ["code", "pycharm", "intellij", "idea", "cursor"]):
        return "coding"

    return "other"