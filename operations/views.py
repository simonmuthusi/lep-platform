from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.permissions import CountryRecordPermission, can_write_country
from operations.models import BeneficiaryRecord
from operations.serializers import (
    BeneficiaryRecordSerializer,
    RecordTransitionSerializer,
)
from operations.services import transition_record

class BeneficiaryRecordViewSet(viewsets.ModelViewSet):
    """Expose beneficiary records while enforcing user and country permissions."""

    serializer_class = BeneficiaryRecordSerializer
    permission_classes = (IsAuthenticated, CountryRecordPermission)
    http_method_names = ("get", "post", "patch", "head", "options")

    def get_queryset(self):
        """Return visible records filtered by country, status, and program."""
        # Restrict records to those visible before applying additional filters.
        records = (
            BeneficiaryRecord.objects.for_user(self.request.user)
            .select_related("country", "program", "created_by")
        )
        country = self.request.query_params.get("country")
        status = self.request.query_params.get("status")
        program = self.request.query_params.get("program")
        if country:
            records = records.filter(country__code=country)
        if status:
            records = records.filter(status=status)
        if program:
            records = records.filter(program_id=program)
        return records

    def perform_create(self, serializer):
        country = serializer.validated_data["country"]
        # Country-level write access is required in addition to authentication.
        if not can_write_country(self.request.user, country):
            raise PermissionDenied("You do not have write access to this country.")
        serializer.save()

    @action(detail=True, methods=("post",), url_path="transition")
    def transition(self, request, pk=None):  # pylint: disable=unused-argument
        record = self.get_object()
        # Only users with write access to the record's country may change its status.
        if not can_write_country(request.user, record.country):
            raise PermissionDenied("You do not have write access to this country.")
        serializer = RecordTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        record = transition_record(
            record=record,
            actor=request.user,
            target_status=serializer.validated_data["status"],
        )
        return Response(
            BeneficiaryRecordSerializer(
                record,
                context=self.get_serializer_context(),
            ).data
        )
