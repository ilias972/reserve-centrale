"""Strict settings for a lasting installation. See docs/SELF_HOSTING.md."""

import os

from django.core.exceptions import ImproperlyConfigured

from config.environment import database, is_local_database, required

from .base import *  # noqa: F403

if len(SECRET_KEY) < 50:  # noqa: F405
    raise ImproperlyConfigured("The production DJANGO_SECRET_KEY is too short.")
ALLOWED_HOSTS = required("DJANGO_ALLOWED_HOSTS").split(",")
if is_local_database(required("DATABASE_HOST")):
    DATABASES = {"default": database("runtime")}
else:
    # Over a network, the connection must be encrypted and the server verified.
    DATABASES = {"default": database("runtime", sslmode="verify-full")}
    DATABASES["default"]["OPTIONS"]["sslrootcert"] = required("DATABASE_SSLROOTCERT")
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_NAME = "__Host-reserve_session"
CSRF_COOKIE_SECURE = True
LANGUAGE_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "0"))
if os.environ.get("BEHIND_REVERSE_PROXY") == "1":
    # Only when the proxy is the single way in and sets both headers itself, as in deploy/.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    MIDDLEWARE = ["apps.core.middleware.ProxyClientAddressMiddleware", *MIDDLEWARE]  # noqa: F405
