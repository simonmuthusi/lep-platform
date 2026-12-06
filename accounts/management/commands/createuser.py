from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from accounts.services import create_managed_user
from tenancy.models import Country


class Command(BaseCommand):
    help = "Interactively create a LEP platform user."

    def handle(self, *_args, **_options):
        self.stdout.write("Create a LEP platform user.")
        username = self._prompt_field(User.USERNAME_FIELD)
        while User.objects.filter(username__iexact=username).exists():
            self.stderr.write("Error: That username is already taken.")
            username = self._prompt_field(User.USERNAME_FIELD)

        email = self._prompt_field("email")
        first_name = self._prompt_field("first_name")
        last_name = self._prompt_field("last_name")
        role = self._prompt_role()
        countries = self._prompt_countries(role)
        password = self._prompt_password(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
        )

        user = create_managed_user(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
            password=password,
            role=role,
            countries=countries,
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Created {user.username} with role {user.get_role_display()}."
            )
        )

    def _prompt_field(self, field_name):
        field = User._meta.get_field(field_name)
        label = field.verbose_name.replace("_", " ").capitalize()
        optional = " (optional)" if field.blank else ""
        while True:
            raw_value = input(f"{label}{optional}: ").strip()
            try:
                return field.clean(raw_value, None)
            except ValidationError as error:
                self.stderr.write(f"Error: {'; '.join(error.messages)}")

    def _prompt_role(self):
        roles = list(User.Role.choices)
        self.stdout.write("Choose a role:")
        for index, (role, label) in enumerate(roles, start=1):
            self.stdout.write(f"  {index}. {label} ({role})")

        while True:
            value = input("Role number: ").strip()
            try:
                index = int(value)
            except ValueError:
                index = 0
            if 1 <= index <= len(roles):
                return roles[index - 1][0]
            self.stderr.write("Error: Choose a valid role number.")

    def _prompt_countries(self, role):
        if role == User.Role.LEP_ADMIN:
            self.stdout.write("LEP Administrators do not need country assignments.")
            return []

        available_countries = list(Country.objects.filter(is_active=True))
        if not available_countries:
            raise CommandError(
                "No active countries exist. Add an active country before creating "
                "a country user."
            )

        self.stdout.write("Available countries:")
        for country in available_countries:
            self.stdout.write(f"  {country.code} - {country.name}")

        while True:
            value = input("Country codes (comma-separated): ")
            codes = [code.strip() for code in value.split(",") if code.strip()]
            if not codes:
                self.stderr.write("Error: Select at least one country.")
                continue
            if len(codes) != len(set(codes)):
                self.stderr.write("Error: Country codes must not be duplicated.")
                continue

            countries_by_code = {
                country.code: country
                for country in Country.objects.filter(
                    code__in=codes,
                    is_active=True,
                )
            }
            if len(countries_by_code) != len(codes):
                self.stderr.write(
                    "Error: Choose only listed active country codes."
                )
                continue
            return [countries_by_code[code] for code in codes]

    def _prompt_password(self, **user_fields):
        user = User(**user_fields)
        while True:
            password = getpass("Password: ")
            confirmation = getpass("Password (again): ")
            if password != confirmation:
                self.stderr.write("Error: The passwords did not match.")
                continue
            if not password.strip():
                self.stderr.write("Error: Blank passwords are not allowed.")
                continue
            try:
                validate_password(password, user)
            except ValidationError as error:
                self.stderr.write(f"Error: {'; '.join(error.messages)}")
                continue
            return password
