from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter
from rest_framework.reverse import reverse
from rest_framework.response import Response

from accounts.views import UserManagementListCreateAPIView
from operations.views import BeneficiaryRecordViewSet
from tenancy.views import (
    CentralDashboardAPIView,
    CountryDashboardAPIView,
    CountryDetailAPIView,
    CountryListAPIView,
    ProgramListAPIView,
)


class VersionedAPIRootView(DefaultRouter.APIRootView):
    """Provide links to the available API endpoints."""

    def get(self, request, *args, **kwargs):
        """Return the versioned API root response."""
        root_url = reverse("api-root", request=request).rstrip("/")
        return Response(
            {
                "token (POST)": reverse("api-token", request=request),
                "users (GET, POST)": reverse("api-users", request=request),
                "countries (GET)": reverse("api-countries", request=request),
                "country detail (GET)": f"{root_url}/countries/{{code}}/",
                "country dashboard (GET)": f"{root_url}/countries/{{code}}/dashboard/",
                "programs (GET)": reverse("api-programs", request=request),
                "central dashboard (GET)": reverse(
                    "api-central-dashboard",
                    request=request,
                ),
                "records (GET, POST)": reverse("record-list", request=request),
                "record detail (GET, PATCH)": f"{root_url}/records/{{uuid}}/",
                "record transition (POST)": (
                    f"{root_url}/records/{{uuid}}/transition/"
                ),
                "central dashboard (GET)": reverse(
                    "api-central-dashboard",
                    request=request,
                ),

            }
        )


class VersionedDefaultRouter(DefaultRouter):
    """Configure the API root view used by the default router."""

    APIRootView = VersionedAPIRootView


# Register API routes for beneficiary records.
router = VersionedDefaultRouter()
router.register("records", BeneficiaryRecordViewSet, basename="record")


# Map API paths to authentication, account, tenancy, and operations views.
urlpatterns = [
    path("auth/token/", obtain_auth_token, name="api-token"),
    path("users/", UserManagementListCreateAPIView.as_view(), name="api-users"),
    path("countries/", CountryListAPIView.as_view(), name="api-countries"),
    path(
        "countries/<slug:code>/dashboard/",
        CountryDashboardAPIView.as_view(),
        name="api-country-dashboard",
    ),
    path(
        "countries/<slug:code>/",
        CountryDetailAPIView.as_view(),
        name="api-country-detail",
    ),
    path("programs/", ProgramListAPIView.as_view(), name="api-programs"),
    path("dashboard/", CentralDashboardAPIView.as_view(), name="api-central-dashboard"),
    path("", include(router.urls)),
]
