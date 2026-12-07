from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from core.permissions import can_access_country
from core.querysets import is_lep_admin
from operations.models import BeneficiaryRecord
from operations.services import central_dashboard_data, country_dashboard_data
from tenancy.models import Country


@login_required
def home(request):
    if is_lep_admin(request.user):
        return central_dashboard(request)

    membership = (
        request.user.country_memberships.filter(
            is_active=True,
            country__is_active=True,
        )
        .select_related("country")
        .order_by("country__name")
        .first()
    )
    if membership is None:
        raise PermissionDenied("Your account is not assigned to an active country.")
    return redirect("country-dashboard", country_code=membership.country.code)


@login_required
def central_dashboard(request):
    if not is_lep_admin(request.user):
        raise PermissionDenied(
            "The central dashboard is restricted to LEP administrators."
        )

    stats = central_dashboard_data()
    totals = {row["code"]: row["total_records"] for row in stats["countries"]}
    countries = [
        {
            "name": country.name,
            "code": country.code,
            "beneficiaries": totals.get(country.code, 0),
        }
        for country in Country.objects.filter(is_active=True).order_by("name")
    ]
    return render(
        request,
        "core/dashboard.html",
        {"countries": countries, "total_records": stats["total_records"]},
    )


@login_required
def country_dashboard(request, country_code):
    country = get_object_or_404(
        Country.objects.for_user(request.user, country_lookup=""),
        code=country_code,
        is_active=True,
    )
    if not can_access_country(request.user, country):
        raise PermissionDenied("You do not have access to this country.")

    records = (
        BeneficiaryRecord.objects.filter(country=country)
        .select_related("program")
        .order_by("-registered_at", "-created_at")
    )
    page_obj = Paginator(records, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "country_dashboard.html",
        {
            "country": country,
            "stats": country_dashboard_data(country),
            "records": page_obj.object_list,
            "page_obj": page_obj,
        },
    )
