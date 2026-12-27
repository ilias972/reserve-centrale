"""Address and sign-in of the demo when GitHub Codespaces runs it."""

import os
from unittest.mock import patch

from django.conf import settings
from django.test import Client, TestCase, override_settings

from scripts import docker_demo

from .test_accounts import FICTIVE_PASSWORD, AccountFixtures


class CodespacesTests(AccountFixtures, TestCase):
    def address(self, name):
        with patch.dict(os.environ, {"CODESPACE_NAME": name}):
            return docker_demo.codespace_address("8000")

    def sign_in(self, origin):
        client = Client(enforce_csrf_checks=True, headers={"host": "localhost:8000"})
        client.get("/connexion")
        return client.post(
            "/api/v1/auth/login",
            {"identifier": self.assistant.username, "password": FICTIVE_PASSWORD},
            content_type="application/json",
            headers={"origin": origin, "x-csrftoken": client.cookies["csrftoken"].value},
        ).status_code

    def test_an_ordinary_computer_has_no_public_address(self):
        self.assertIsNone(self.address(""))

    @override_settings()
    def test_a_visitor_can_sign_in_through_github(self):
        address = self.address("fictional-space")
        self.assertEqual(address, "https://fictional-space-8000.app.github.dev")
        self.assertEqual(self.sign_in(address), 403)
        docker_demo.trust_codespace(settings, address, "8000")
        # Depending on its version, the GitHub proxy rewrites the origin or passes it on.
        for origin in (address, "http://localhost:8000", "https://localhost:8000"):
            with self.subTest(origin=origin):
                self.assertEqual(self.sign_in(origin), 200)
        self.assertEqual(self.sign_in("https://other-space-8000.app.github.dev"), 403)
