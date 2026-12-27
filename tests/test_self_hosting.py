"""Settings used by deploy/: one server, PostgreSQL on a Unix socket, HTTPS at the proxy."""

import json
import os
import subprocess
import sys
import tomllib

from django.conf import settings
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase

from apps.core.middleware import ProxyClientAddressMiddleware
from config.environment import is_local_database

PROXY_MIDDLEWARE = "apps.core.middleware.ProxyClientAddressMiddleware"
READ_SETTINGS = """
import json
import config.settings.production as s
print(json.dumps({
    "database": s.DATABASES["default"]["OPTIONS"],
    "middleware": s.MIDDLEWARE[0],
    "proxy": getattr(s, "SECURE_PROXY_SSL_HEADER", None),
    "hosts": s.ALLOWED_HOSTS,
    "zone": s.TIME_ZONE,
}))
"""


class VersionTests(SimpleTestCase):
    def test_the_guide_installs_the_image_of_this_version(self):
        def read(name):
            return (settings.BASE_DIR / name).read_text()

        version = tomllib.loads(read("pyproject.toml"))["project"]["version"]
        image = f"  image: ghcr.io/ilias972/reserve-centrale:{version}\n"
        self.assertIn(image, read("deploy/docker-compose.yml"))
        self.assertIn(f"git switch --detach v{version}\ncd deploy\n", read("docs/SELF_HOSTING.md"))


class ProductionSettingsTests(SimpleTestCase):
    def production(self, **changes):
        environment = {
            "PATH": os.environ["PATH"],
            "DJANGO_SECRET_KEY": "x" * 64,
            "DJANGO_ALLOWED_HOSTS": "stock.example.org",
            "OPERATION_GENERATION": "generation",
            "DATABASE_HOST": "/var/run/postgresql",
            "DATABASE_PORT": "5432",
            "DATABASE_NAME": "reserve_centrale",
            "RUNTIME_DATABASE_USER": "runtime",
            "RUNTIME_DATABASE_PASSWORD": "fictitious",
            **changes,
        }
        return subprocess.run(  # noqa: S603
            [sys.executable, "-c", READ_SETTINGS],
            cwd=settings.BASE_DIR,
            env=environment,
            capture_output=True,
            text=True,
            timeout=20,
        )

    def values(self, **changes):
        result = self.production(**changes)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_a_database_on_the_same_machine_needs_no_certificate(self):
        for host in ("/var/run/postgresql", "127.0.0.1"):
            with self.subTest(host=host):
                values = self.values(DATABASE_HOST=host)
                self.assertEqual(values["database"]["sslmode"], "disable")
                self.assertEqual(values["hosts"], ["stock.example.org"])

    def test_a_database_over_the_network_must_be_verified(self):
        refused = self.production(DATABASE_HOST="db.example.org")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("DATABASE_SSLROOTCERT", refused.stderr)
        values = self.values(DATABASE_HOST="db.example.org", DATABASE_SSLROOTCERT="/ca.pem")
        self.assertEqual(values["database"]["sslmode"], "verify-full")
        self.assertEqual(values["database"]["sslrootcert"], "/ca.pem")

    def test_proxy_headers_are_trusted_only_when_a_proxy_is_declared(self):
        alone = self.values()
        self.assertIsNone(alone["proxy"])
        self.assertNotEqual(alone["middleware"], PROXY_MIDDLEWARE)
        behind = self.values(BEHIND_REVERSE_PROXY="1")
        self.assertEqual(behind["proxy"], ["HTTP_X_FORWARDED_PROTO", "https"])
        self.assertEqual(behind["middleware"], PROXY_MIDDLEWARE)
        self.assertNotIn(PROXY_MIDDLEWARE, settings.MIDDLEWARE)

    def test_the_time_zone_is_a_setting(self):
        self.assertEqual(self.values()["zone"], "Europe/Paris")
        self.assertEqual(self.values(TIME_ZONE="Africa/Casablanca")["zone"], "Africa/Casablanca")

    def test_local_database_hosts(self):
        for host in ("127.0.0.1", "localhost", "::1", "/var/run/postgresql"):
            self.assertTrue(is_local_database(host), host)
        for host in ("db", "db.example.org", "10.0.0.5", "localhost.example.org"):
            self.assertFalse(is_local_database(host), host)


class ProxyClientAddressTests(SimpleTestCase):
    def address(self, **headers):
        request = RequestFactory().get("/", REMOTE_ADDR="172.18.0.4", **headers)
        ProxyClientAddressMiddleware(lambda _request: HttpResponse())(request)
        return request.META["REMOTE_ADDR"]

    def test_the_visitor_address_replaces_the_proxy_address(self):
        self.assertEqual(self.address(HTTP_X_REAL_IP="203.0.113.7"), "203.0.113.7")
        self.assertEqual(self.address(HTTP_X_REAL_IP=" "), "172.18.0.4")
        self.assertEqual(self.address(HTTP_X_FORWARDED_FOR="203.0.113.7"), "172.18.0.4")
