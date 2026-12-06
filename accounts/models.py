from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.db import models

from core.models import UUIDTimeStampedModel


class UserManager(DjangoUserManager):
    """Manage users and assign the administrator role to superusers."""

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields["role"] = User.Role.LEP_ADMIN
        return super().create_superuser(
            username,
            email=email,
            password=password,
            **extra_fields,
        )


class User(AbstractUser):
    """Represent a user account and its role and country memberships."""

    class Role(models.TextChoices):
        """Define the roles available to users."""

        LEP_ADMIN = "LEP_ADMIN", "LEP Administrator"
        COUNTRY_ADMIN = "COUNTRY_ADMIN", "Country Administrator"
        COUNTRY_OFFICER = "COUNTRY_OFFICER", "Country Officer"

    REQUIRED_FIELDS = ["email", "first_name", "last_name"]

    role = models.CharField(
        max_length=24,
        choices=Role.choices,
        default=Role.COUNTRY_OFFICER,
        db_index=True,
    )
    countries = models.ManyToManyField(
        "tenancy.Country",
        through="CountryMembership",
        related_name="users",
        blank=True,
    )

    objects = UserManager()

    def __str__(self):
        return self.get_full_name() or self.username


class CountryMembership(UUIDTimeStampedModel):
    """Associate a user with a country and track membership status."""

    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="country_memberships",
    )
    country = models.ForeignKey(
        "tenancy.Country",
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("user", "country"),
                name="unique_user_country_membership",
            ),
        ]
        indexes = [
            models.Index(fields=("country", "is_active")),
            models.Index(fields=("user", "is_active")),
        ]

    def __str__(self):
        return f"{self.user} @ {self.country}"
