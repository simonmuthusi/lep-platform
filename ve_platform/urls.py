from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)

urlpatterns = [
    # Admin site
    path("admin/", admin.site.urls),
    # Dashboard and core app URLs
    path("", include("dashboard.urls")),
    path("", include("core.urls")),
    # API URLs (versioned)
    path("api/v1/", include("api.urls")),
    # API schema and documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    # Swagger UI for API documentation
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="api-schema"),
        name="api-docs",
    ),
]
