from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.permissions import IsLEPAdmin
from tenancy.models import Country, Program
from tenancy.serializers import (
    CentralDashboardSerializer,
    CountryDashboardSerializer,
    CountrySerializer,
    ProgramSerializer,
)
from operations.services import central_dashboard_data, country_dashboard_data


class CountryListAPIView(generics.ListAPIView):
    serializer_class = CountrySerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Country.objects.for_user(
            self.request.user,
            country_lookup="",
        ).filter(is_active=True).prefetch_related("configuration")


class CountryDetailAPIView(generics.RetrieveAPIView):
    serializer_class = CountrySerializer
    permission_classes = (IsAuthenticated,)
    lookup_field = "code"

    def get_queryset(self):
        return Country.objects.for_user(
            self.request.user,
            country_lookup="",
        ).filter(is_active=True).prefetch_related("configuration")


class CountryDashboardAPIView(generics.GenericAPIView):
    permission_classes = (IsAuthenticated,)
    serializer_class = CountryDashboardSerializer

    def get(self, request, code):
        country = get_object_or_404(
            Country.objects.for_user(request.user, country_lookup=""),
            code=code,
            is_active=True,
        )
        return Response(country_dashboard_data(country))


class CentralDashboardAPIView(generics.GenericAPIView):
    permission_classes = (IsAuthenticated, IsLEPAdmin)
    serializer_class = CentralDashboardSerializer

    def get(self, request):
        return Response(central_dashboard_data())


class ProgramListAPIView(generics.ListAPIView):
    serializer_class = ProgramSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        programs = Program.objects.for_user(self.request.user).filter(is_active=True)
        country_code = self.request.query_params.get("country")
        if country_code:
            programs = programs.filter(country__code=country_code)
        return programs.select_related("country")
