"""
Production Django settings for Placement Enquiry System.

Usage:
    DJANGO_SETTINGS_MODULE=config.settings_prod
Ensure SECRET_KEY, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, and PostgreSQL
variables are set in the environment or .env before starting the server.
"""

import os
from django.core.exceptions import ImproperlyConfigured

# Force DEBUG=False before loading base settings so production guards apply.
os.environ["DEBUG"] = "False"

from .settings import *  # noqa: E402, F403

DEBUG = False

if not SECRET_KEY or SECRET_KEY.startswith("django-insecure-"):  # noqa: F405
    raise ImproperlyConfigured(
        "Production requires a secure SECRET_KEY environment variable."
    )

if not ALLOWED_HOSTS:  # noqa: F405
    raise ImproperlyConfigured(
        "Production requires ALLOWED_HOSTS to be configured."
    )

SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "True").lower() in ("true", "1", "yes")
CSRF_COOKIE_SECURE = os.getenv("CSRF_COOKIE_SECURE", "True").lower() in ("true", "1", "yes")
SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "True").lower() in ("true", "1", "yes")
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv("SECURE_HSTS_INCLUDE_SUBDOMAINS", "True").lower() in ("true", "1", "yes")
SECURE_HSTS_PRELOAD = os.getenv("SECURE_HSTS_PRELOAD", "False").lower() in ("true", "1", "yes")
