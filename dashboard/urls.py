from django.urls import path

from dashboard import views

# Dashboard URL patterns.
urlpatterns = [
    # Show the main dashboard overview.
    path("", views.home, name="dashboard"),
    # Show the dashboard for a specific country.
    path(
        "countries/<slug:country_code>/",
        views.country_dashboard,
        name="country-dashboard",
    ),
]
