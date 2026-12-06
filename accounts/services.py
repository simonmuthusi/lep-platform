"""Services for creating and managing account-related data."""

from django.db import transaction

from accounts.models import CountryMembership, User


@transaction.atomic
def create_managed_user(
    *,
    username,
    email="",
    first_name="",
    last_name="",
    password,
    role,
    countries,
):
    """Create a user and assign memberships to the selected countries atomically."""
    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        role=role,
        first_name=first_name,
        last_name=last_name,
    )

    # Keep the user and all country assignments together in one transaction.
    CountryMembership.objects.bulk_create(
        [CountryMembership(user=user, country=country) for country in countries]
    )
    return user
