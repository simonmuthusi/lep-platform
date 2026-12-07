from django.core.management.base import BaseCommand, CommandError

from accounts.management.passwords import prompt_for_password
from accounts.models import User
from accounts.services import create_managed_user
from tenancy.models import Country


SEEDED_USERS = (
    {
        "username": "demo-lep-admin",
        "email": "demo-lep-admin@example.test",
        "first_name": "Demo LEP",
        "last_name": "Administrator",
        "role": User.Role.LEP_ADMIN,
        "country_code": None,
    },
    {
        "username": "demo-country-admin",
        "email": "demo-country-admin@example.test",
        "first_name": "Demo Country",
        "last_name": "Administrator",
        "role": User.Role.COUNTRY_ADMIN,
        "country_code": "westeros",
    },
    {
        "username": "demo-country-officer",
        "email": "demo-country-officer@example.test",
        "first_name": "Demo Country",
        "last_name": "Officer",
        "role": User.Role.COUNTRY_OFFICER,
        "country_code": "essos",
    },
)


class Command(BaseCommand):
    help = "Seed one login-capable demo user for each LEP role."

    def handle(self, *_args, **_options):
        country_codes = {
            entry["country_code"]
            for entry in SEEDED_USERS
            if entry["country_code"]
        }
        countries = {
            country.code: country
            for country in Country.objects.filter(
                code__in=country_codes,
                is_active=True,
            )
        }
        missing_countries = country_codes - countries.keys()
        if missing_countries:
            missing = ", ".join(sorted(missing_countries))
            raise CommandError(
                "Run `python manage.py seed_data` first. Missing active countries: "
                f"{missing}."
            )

        created_count = 0
        for user_data in SEEDED_USERS:
            username = user_data["username"]
            existing_user = User.objects.filter(username__iexact=username).first()
            country = (
                countries[user_data["country_code"]]
                if user_data["country_code"]
                else None
            )

            if existing_user:
                if existing_user.username != username:
                    raise CommandError(
                        f"Username {username!r} conflicts with an existing account."
                    )
                if existing_user.role != user_data["role"]:
                    raise CommandError(
                        f"Existing user {username!r} has role {existing_user.role}; "
                        f"expected {user_data['role']}."
                    )
                if country:
                    existing_user.country_memberships.update_or_create(
                        country=country,
                        defaults={"is_active": True},
                    )
                self.stdout.write(f"Keeping existing seeded user {username}.")
                continue

            user = User(
                username=username,
                email=user_data["email"],
                first_name=user_data["first_name"],
                last_name=user_data["last_name"],
            )
            password = prompt_for_password(user, self.stderr)
            create_managed_user(
                username=username,
                email=user_data["email"],
                first_name=user_data["first_name"],
                last_name=user_data["last_name"],
                password=password,
                role=user_data["role"],
                countries=[country] if country else [],
            )
            created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {created_count} new demo user(s); existing seeded users "
                "and their passwords were preserved."
            )
        )
