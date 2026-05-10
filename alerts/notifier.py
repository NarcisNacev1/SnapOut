from plyer import notification


def show_alert(message):
    notification.notify(
        title="Snap Out",
        message=message,
        timeout=5
    )