from django.http import JsonResponse


def healthz(request):
    """Простой liveness-проба для Docker/nginx (без обращения к БД)."""
    return JsonResponse({"status": "ok"})
