"""Health-check endpoints."""

from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse


def healthz(request: HttpRequest) -> HttpResponse:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return JsonResponse({"status": "ok", "db": "ok"}, status=200)
    except Exception:
        return JsonResponse({"status": "degraded", "db": "down"}, status=503)
