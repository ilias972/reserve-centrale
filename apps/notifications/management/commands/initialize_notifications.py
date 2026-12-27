from django.core.management.base import BaseCommand

from apps.notifications.dispatcher import initialize


class Command(BaseCommand):
    help = "Turn on notifications without replaying earlier events. Nothing is sent outside."

    def handle(self, *args, **options):
        row = initialize()
        self.stdout.write(
            f"Notifications have been on since {row.started_at.isoformat()}. Earlier events are left out."
        )
