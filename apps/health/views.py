"""Health-check endpoints. Real implementation in Task 19."""
from django.http import JsonResponse


def healthz(request):  # type: ignore[no-untyped-def]
    return JsonResponse({"status": "ok", "db": "unknown"}, status=200)
