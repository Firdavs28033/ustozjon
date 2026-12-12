from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    name = "ustozjon.notifications"
    label = "notifications"

    def ready(self) -> None:
        from . import events

        events.register()
