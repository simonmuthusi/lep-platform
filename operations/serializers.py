from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from core.permissions import can_write_country
from operations.models import BeneficiaryRecord
from operations.services import register_record, update_record
from tenancy.models import Country, Program


class BeneficiaryRecordSerializer(serializers.ModelSerializer):
    """Serialize and validate beneficiary record data."""

    country = serializers.SlugRelatedField(
        queryset=Country.objects.filter(is_active=True),
        slug_field="code",
    )
    program = serializers.PrimaryKeyRelatedField(
        queryset=Program.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    created_by = serializers.CharField(source="created_by.username", read_only=True)
    status = serializers.CharField(read_only=True)

    class Meta:
        model = BeneficiaryRecord
        fields = (
            "id",
            "country",
            "reference",
            "beneficiary_name",
            "district",
            "program",
            "status",
            "custom_data",
            "registered_at",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate(self, attrs):
        """Validate country permissions and beneficiary record relationships."""
        country = attrs.get("country")
        if country is None and self.instance:
            country = self.instance.country
        request = self.context.get("request")
        if request and not can_write_country(request.user, country):
            raise PermissionDenied("You do not have write access to this country.")

        program = attrs.get("program", getattr(self.instance, "program", None))
        if program and country and program.country_id != country.pk:
            raise serializers.ValidationError(
                {"program": "The selected program belongs to another country."}
            )
        reference = attrs.get("reference")
        if reference and country:
            existing_records = BeneficiaryRecord.objects.filter(
                country=country,
                reference=reference,
            )
            if self.instance:
                existing_records = existing_records.exclude(pk=self.instance.pk)
            if existing_records.exists():
                raise serializers.ValidationError(
                        {
                            "reference": (
                                "This reference already exists in the selected country."
                            )
                        }
                )

        custom_data = attrs.get("custom_data")
        if custom_data is not None and not isinstance(custom_data, dict):
            raise serializers.ValidationError(
                {"custom_data": "This field must be a JSON object."}
            )
        return attrs

    def create(self, validated_data):
        """Create a beneficiary record using the current request user."""
        actor = self.context["request"].user
        return register_record(actor=actor, **validated_data)

    def update(self, instance, validated_data):
        """Update a beneficiary record using the current request user."""
        return update_record(
            record=instance,
            actor=self.context["request"].user,
            fields=validated_data,
        )


class RecordTransitionSerializer(serializers.Serializer):
    """Serialize a requested status transition for a record."""

    status = serializers.ChoiceField(choices=BeneficiaryRecord.Status.choices)
