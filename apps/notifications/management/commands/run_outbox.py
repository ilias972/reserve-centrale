import time
from functools import partial

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections

from apps.notifications.worker import drain


class Command(BaseCommand):
    help = "Process the notifications. Nothing is sent outside by default."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--limit", type=int, default=100)
        parser.add_argument("--allow-external", action="store_true")
        parser.add_argument(
            "--work-item",
            help="Process a single notification (reserved for the A10 trial).",
        )
        parser.add_argument(
            "--project-only",
            action="store_true",
            help="Only turn the chosen event into notifications, without sending anything.",
        )
        parser.add_argument("--heartbeat-file")

    def handle(self, *args, **options):
        if not 1 <= options["limit"] <= 1000:
            raise CommandError("The limit must be between 1 and 1000.")
        from django.conf import settings

        if getattr(settings, "M11_RESTORED", False):
            raise CommandError(
                "Isolated restore: the worker stays off until a person has checked the data."
            )

        from apps.notifications.models import Activation

        if not Activation.objects.filter(pk=1).exists():
            raise CommandError("Run initialize_notifications before starting the worker.")
        if options["allow_external"] and not settings.NOTIFICATION_EXTERNAL_ALLOWED:
            raise CommandError("The configuration does not allow external sending.")
        if options["project_only"]:
            if not options["work_item"] or not options["once"] or options["allow_external"]:
                raise CommandError(
                    "--project-only needs --work-item and --once, without --allow-external."
                )
            if not getattr(settings, "PUSH_SINGLE_TARGET_TEST_MODE", False):
                raise CommandError("--project-only is reserved for the A10 iPhone trial.")
            from apps.notifications.models import WorkItem
            from apps.notifications.worker import claim, perform

            item = WorkItem.objects.filter(pk=options["work_item"], kind="EVENT").first()
            if item is None:
                raise CommandError("This work item is not an event to turn into notifications.")
            attempt = claim(work_item_id=item.pk)
            if attempt is None:
                raise CommandError("This event is not ready to be turned into notifications.")
            perform(attempt, allow_external=False)
            self.stdout.write("1 event turned into notifications. Nothing was sent outside.")
            return
        if options["work_item"]:
            if not options["once"] or not options["allow_external"]:
                raise CommandError("--work-item needs --once and --allow-external.")
            if not getattr(settings, "PUSH_SINGLE_TARGET_TEST_MODE", False):
                raise CommandError("--work-item is reserved for the A10 iPhone trial.")
            from apps.notifications.models import WorkItem
            from apps.notifications.worker import claim, perform

            item = (
                WorkItem.objects.select_related("subscription")
                .filter(pk=options["work_item"])
                .first()
            )
            if (
                item is None
                or item.kind != "PUSH"
                or item.subscription_id is None
                or str(item.subscription_id) != settings.PUSH_TEST_ALLOWED_SUBSCRIPTION_ID
                or str(item.subscription.user_id) != settings.PUSH_TEST_ALLOWED_USER_ID
            ):
                raise CommandError(
                    "This work item does not target the authorised iPhone subscription."
                )
            attempt = claim(work_item_id=item.pk)
            if attempt is None:
                raise CommandError("This work item is not ready to be processed.")
            perform(attempt, allow_external=True)
            self.stdout.write("1 PUSH work item processed.")
            return
        if options["allow_external"] and getattr(settings, "PUSH_SINGLE_TARGET_TEST_MODE", False):
            raise CommandError(
                "During the A10 trial, name one PUSH --work-item. Sending several outside is not allowed."
            )
        try:
            while True:
                if options["heartbeat_file"]:
                    from apps.core.diagnostics import heartbeat

                    heartbeat(options["heartbeat_file"])
                close_old_connections()
                progress = None
                if options["heartbeat_file"]:
                    progress = partial(heartbeat, options["heartbeat_file"])
                count = drain(
                    limit=options["limit"],
                    allow_external=options["allow_external"],
                    on_progress=progress,
                )
                if options["once"]:
                    self.stdout.write(f"{count} attempt(s) processed.")
                    return
                time.sleep(1)
        except KeyboardInterrupt:
            self.stdout.write("Worker stopped. No stock data was changed.")
        finally:
            if options["heartbeat_file"]:
                from apps.core.diagnostics import heartbeat

                heartbeat(options["heartbeat_file"], state="STOPPED")
