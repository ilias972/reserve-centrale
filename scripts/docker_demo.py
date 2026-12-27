"""Start the throwaway demo described in docker-compose.yml.

Follows docs/INSTALLATION.md and docs/DEMO.md on an empty database: migrate, create the
manager, replace the temporary password, add fictitious data, then start the server.
"""

import io
import logging
import os
import re
import secrets
import sys
import uuid
from pathlib import Path

MANAGER = "demo_manager"


def run(command, *arguments):
    from django.core.management import call_command

    output = io.StringIO()
    call_command(command, *arguments, stdout=output)
    return output.getvalue()


def create_manager(language):
    """seed_demo refuses to run until the manager has replaced the temporary password."""
    from django.test import Client
    from django.utils.translation import gettext, override

    from apps.accounts.services import bootstrap_admin
    from apps.core.management.commands.seed_demo import demo_password

    with override(language):
        display_name = gettext("Gestionnaire — démonstration")
    _, temporary = bootstrap_admin(username=MANAGER, display_name=display_name)
    password = demo_password()
    client = Client(SERVER_NAME="127.0.0.1")
    for path, body in (
        ("/api/v1/auth/login", {"identifier": MANAGER, "password": temporary}),
        (
            "/api/v1/auth/change-password",
            {"current_password": temporary, "new_password": password},
        ),
        ("/api/v1/auth/logout", {}),
    ):
        response = client.post(path, body, content_type="application/json")
        if response.status_code != 200:
            raise SystemExit(f"Demo setup stopped at {path} (HTTP {response.status_code}).")
    return password


def codespace_address(port):
    """Address given by GitHub Codespaces to its visitor, or None on an ordinary computer."""
    name = os.environ.get("CODESPACE_NAME")
    domain = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
    return f"https://{name}-{port}.{domain}" if name else None


def trust_codespace(settings, address, port):
    """GitHub passes the visitor's requests on as if they came from localhost."""
    settings.ALLOWED_HOSTS = [*settings.ALLOWED_HOSTS, address.removeprefix("https://")]
    settings.CSRF_TRUSTED_ORIGINS = [
        address,
        f"https://localhost:{port}",
        f"http://localhost:{port}",
    ]


def main():
    if os.environ.get("ALLOW_FICTITIOUS_DEMO_SEED") != "1":
        raise SystemExit("Start the demo with: docker compose up")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    os.environ.setdefault("DJANGO_SECRET_KEY", secrets.token_urlsafe(64))
    os.environ.setdefault("OPERATION_GENERATION", str(uuid.uuid4()))

    import django

    django.setup()
    # Only log problems, so that the accounts printed below stay on screen.
    logging.disable(logging.INFO)
    from django.conf import settings

    from apps.accounts.models import User

    language = os.environ.get("DEMO_LANGUAGE", "en")
    if language not in dict(settings.LANGUAGES):
        raise SystemExit(f"DEMO_LANGUAGE must be one of: {', '.join(dict(settings.LANGUAGES))}")
    # The first page opens in the same language as the demo data.
    settings.LANGUAGE_CODE = language
    port = os.environ.get("DEMO_PORT", "8000")
    codespace = codespace_address(port)
    if codespace:
        trust_codespace(settings, codespace, port)

    print("Creating the database...")
    run("migrate", "--noinput")
    if User.objects.exists():
        raise SystemExit(
            "This demo already has data. To start a new one, run:\n"
            "  docker compose down\n"
            "  docker compose up"
        )

    print("Adding fictitious data...")
    password = create_manager(language)
    seeded = run(
        "seed_demo",
        f"--language={language}",
        f"--confirm-demo-database={os.environ['DATABASE_NAME']}",
    )
    accounts = [*re.findall(r"^(demo_\w+): (\S+)$", seeded, re.MULTILINE), (MANAGER, password)]

    print("Fictitious data only.", end=" ")
    if codespace:
        print("When you are done, delete this codespace: https://github.com/codespaces")
    else:
        print("Press Ctrl+C to stop; nothing is kept.")
    # The address and the accounts come last, so that they stay visible in a small terminal.
    line = "-" * 68
    print(line)
    print(f"Demo ready: {codespace or f'http://127.0.0.1:{port}'}/connexion\n")
    for username, value in accounts:
        print(f"{username:<18}{value}")
    print(line)

    # Listens inside the container; docker-compose.yml publishes it on 127.0.0.1 only.
    run("runserver", "0.0.0.0:8000", "--noreload")


if __name__ == "__main__":
    main()
