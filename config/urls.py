from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.urls import include, path
from django.views.decorators.http import require_safe

from accounts.admin_views import ResetPasswordView, UserDetailView, UserListView
from warehouse.views import DashboardView, LoadView, ShuttleView, UnloadView, WarehouseView


@require_safe
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("health/", health),
    path("api/auth/", include("accounts.urls")),
    path("api/dashboard/", DashboardView.as_view()),
    path("api/shuttle/", ShuttleView.as_view()),
    path("api/users/", UserListView.as_view()),
    path("api/users/<int:user_id>/", UserDetailView.as_view()),
    path("api/users/<int:user_id>/reset-password/", ResetPasswordView.as_view()),
    path("api/warehouse/", WarehouseView.as_view()),
    path("api/warehouse/load/", LoadView.as_view()),
    path("api/warehouse/unload/", UnloadView.as_view()),
]
