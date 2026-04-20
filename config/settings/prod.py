"""Production settings. Ingress hardening (Caddy/cloudflared) lands in sub-project #5."""

import os

from config.settings.base import *

DEBUG = False
ALLOWED_HOSTS = [h for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h]

# TODO(#5): Enable Cloudflare-Tunnel-dependent hardening once the tunnel is in place:
# SECURE_HSTS_SECONDS = 31536000           # TODO(#5): enable with Cloudflare Tunnel
# SECURE_HSTS_INCLUDE_SUBDOMAINS = True    # TODO(#5): enable with Cloudflare Tunnel
# SECURE_HSTS_PRELOAD = True               # TODO(#5): enable with Cloudflare Tunnel
# SECURE_SSL_REDIRECT = True               # TODO(#5): Cloudflare handles TLS termination
# SECURE_PROXY_SSL_HEADER = (              # TODO(#5): set when CF-Visitor header is trusted
#     "HTTP_X_FORWARDED_PROTO", "https"
# )
# SESSION_COOKIE_SECURE = True             # TODO(#5): requires HTTPS end-to-end
# CSRF_COOKIE_SECURE = True                # TODO(#5): requires HTTPS end-to-end
