"""Test settings: in-memory SQLite by default; CI overrides via DATABASE_URL."""
import os

from config.settings.base import *  # noqa: F401,F403

if not os.environ.get("DATABASE_URL"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }
