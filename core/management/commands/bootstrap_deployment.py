import os

from django.core.management import BaseCommand, CommandError, call_command
from django.db import transaction

from accounts.models import User
from tenancy.models import Country


class Command(BaseCommand):
    help = "Create the initial superuser and seed an empty deployment database."

    @transaction.atomic
    def handle(self, *_args, **_options):
        if not User.objects.filter(is_superuser=True).exists():
            username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
            email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
            password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
            if not username or not email or not password:
                raise CommandError(
                    "Set DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_EMAIL, "
                    "and DJANGO_SUPERUSER_PASSWORD in the production environment."
                )
            if User.objects.filter(username=username).exists():
                raise CommandError(
                    f"Username {username!r} already exists and is not a superuser."
                )

            User.objects.create_superuser(
                username=username,
                email=email,
                password=password,
            )
            self.stdout.write(self.style.SUCCESS("Created the initial superuser."))
        else:
            self.stdout.write("An existing superuser was found; leaving it unchanged.")

        if Country.objects.exists():
            self.stdout.write("Country data already exists; skipping demo data.")
        else:
            call_command("seed_data", stdout=self.stdout)
