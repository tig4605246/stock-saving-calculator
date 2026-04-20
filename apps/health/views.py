"""Health-check endpoints."""
from django.db import connection
from django.http import JsonResponse


def healthz(request):  # type: ignore[no-untyped-def]
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return JsonResponse({"status": "ok", "db": "ok"}, status=200)
    except Exception:
        return JsonResponse({"status": "degraded", "db": "down"}, status=503)
