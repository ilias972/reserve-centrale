import os

from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from apps.accounts.models import User
from apps.accounts.services import bootstrap_admin
from apps.core.errors import BusinessError
from config.environment import is_local_database


class Command(BaseCommand):
    help = "Explicitly initialize or replace the manager account as the local database owner."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--display-name", required=True)
        parser.add_argument(
            "--confirm",
            "--confirm-local-test",
            dest="confirm_local_test",
            action="store_true",
            required=True,
        )
        parser.add_argument("--replace", help="Username of the manager account to deactivate.")
        parser.add_argument("--reason", help="Why the account is replaced, for the audit history.")

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_user")
            owner = cursor.fetchone()[0]
        if (
            not is_local_database(connection.settings_dict["HOST"])
            or owner != os.environ.get("DATABASE_USER")
            or owner == os.environ.get("RUNTIME_DATABASE_USER")
        ):
            raise CommandError(
                "This command is restricted to the local database owner, never runtime."
            )
        replace = options["replace"]
        if replace:
            managers = User.objects.filter(role=User.Role.ADMIN, is_active=True, username=replace)
            replace = managers.values_list("pk", flat=True).first()
            if replace is None:
                raise CommandError("No active manager account has this username.")
        try:
            user, temporary = bootstrap_admin(
                username=options["username"],
                display_name=options["display_name"],
                replace=replace,
                reason=options["reason"],
            )
        except BusinessError as exc:
            if exc.code == "CONTROLLED_REPLACEMENT_REQUIRED":
                raise CommandError(
                    "A manager account already exists. To replace it, add --replace with its "
                    "username and --reason with at least 10 characters."
                ) from exc
            raise CommandError(exc.message) from exc
        except ValueError as exc:
            raise CommandError("The manager account could not be created.") from exc
        self.stdout.write(f"Manager account created: {user.username} ({user.pk})")
        self.stdout.write(f"Temporary password, shown only once: {temporary}")
        self.stdout.write("Change it at the first sign-in. Do not keep this output.")
