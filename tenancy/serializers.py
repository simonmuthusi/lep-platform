from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from tenancy.models import Country, CountryConfiguration, Program


class CountryConfigurationSerializer(serializers.ModelSerializer):
    """Serialize workflow and settings configuration for a country."""

    class Meta:
        model = CountryConfiguration
        fields = ("workflow_schema", "settings")


class CountrySerializer(serializers.ModelSerializer):
    """Serialize country details and its optional configuration."""

    configuration = serializers.SerializerMethodField()

    class Meta:
        model = Country
        fields = ("id", "name", "code", "is_active", "configuration")

    @extend_schema_field(CountryConfigurationSerializer(allow_null=True))
    def get_configuration(self, obj):
        try:
            return CountryConfigurationSerializer(obj.configuration).data
        except CountryConfiguration.DoesNotExist:
            return None


class ProgramSerializer(serializers.ModelSerializer):
    """Serialize program details, representing its country by country code."""

    country = serializers.SlugRelatedField(read_only=True, slug_field="code")

    class Meta:
        model = Program
        fields = ("id", "country", "name", "code", "description", "is_active")


class CountryStatsSerializer(serializers.Serializer):
    """Serialize a country's identifying details for dashboard statistics."""

    code = serializers.CharField()
    name = serializers.CharField()


class CountryDashboardSerializer(serializers.Serializer):
    """Serialize record totals and status counts for one country."""

    country = CountryStatsSerializer()
    total_records = serializers.IntegerField()
    by_status = serializers.DictField(child=serializers.IntegerField())


class CountryRecordTotalSerializer(serializers.Serializer):
    """Serialize a country's identity and total record count."""

    code = serializers.CharField()
    name = serializers.CharField()
    total_records = serializers.IntegerField()


class CentralDashboardSerializer(serializers.Serializer):
    """Serialize aggregate record statistics across all countries."""

    total_records = serializers.IntegerField()
    by_status = serializers.DictField(child=serializers.IntegerField())
    countries = CountryRecordTotalSerializer(many=True)
