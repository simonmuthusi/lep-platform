from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from drf_spectacular.utils import extend_schema_field

from accounts.models import User
from accounts.services import create_managed_user
from core.querysets import is_lep_admin
from tenancy.models import Country


class UserReadSerializer(serializers.ModelSerializer):
    """Serialize a user and its active country memberships for API responses."""

    country_codes = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "country_codes",
        )

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_country_codes(self, obj):
        """Return active country codes for the user, ordered by code."""
        return list(
            obj.country_memberships.filter(
                is_active=True,
                country__is_active=True,
            )
            .order_by("country__code")
            .values_list("country__code", flat=True)
        )


class ManagedUserCreateSerializer(serializers.Serializer):
    """Validate input and create a user with its assigned countries."""

    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True)
    first_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )
    last_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )
    password = serializers.CharField(write_only=True, validators=[validate_password])
    role = serializers.ChoiceField(choices=User.Role.choices)
    country_codes = serializers.ListField(
        child=serializers.SlugField(max_length=32),
        required=False,
        allow_empty=True,
    )

    def validate_username(self, value):
        """Ensure the requested username is not already in use."""
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                "A user with this username already exists."
            )
        return value

    def validate(self, attrs):
        """Validate role permissions, country assignments, and country data."""
        role = attrs["role"]
        country_codes = attrs.get("country_codes", [])
        actor = self.context["request"].user
        if len(country_codes) != len(set(country_codes)):
            raise serializers.ValidationError(
                {"country_codes": "Country codes must not be duplicated."}
            )

        if role == User.Role.LEP_ADMIN and not is_lep_admin(actor):
            raise PermissionDenied(
                "Only LEP administrators can create LEP administrators."
            )
        if role != User.Role.LEP_ADMIN and not country_codes:
            raise serializers.ValidationError(
                {"country_codes": "At least one country is required for country users."}
            )

        countries = list(
            Country.objects.filter(code__in=set(country_codes), is_active=True)
        )
        if len(countries) != len(set(country_codes)):
            raise serializers.ValidationError(
                {"country_codes": "One or more countries are invalid or inactive."}
            )

        if not is_lep_admin(actor):
            permitted_codes = set(
                actor.country_memberships.filter(is_active=True).values_list(
                    "country__code",
                    flat=True,
                )
            )
            if not set(country_codes).issubset(permitted_codes):
                raise PermissionDenied(
                    "You can only manage users in your assigned countries."
                )

        attrs["countries"] = countries
        return attrs

    def create(self, validated_data):
        """Create the managed user and attach the validated countries."""
        countries = validated_data.pop("countries")
        validated_data.pop("country_codes", None)
        user = create_managed_user(
            **validated_data,
            countries=countries,
        )
        return user
