"""Production settings. Ingress hardening (Caddy/cloudflared) lands in sub-project #5."""
import os

from config.settings.base import *  # noqa: F401,F403

DEBUG = False
ALLOWED_HOSTS = [h for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h]
