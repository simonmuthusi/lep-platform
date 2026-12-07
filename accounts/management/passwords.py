from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


def prompt_for_password(user, stderr):
    while True:
        password = getpass(f"Password for {user.username}: ")
        confirmation = getpass("Password (again): ")
        if password != confirmation:
            stderr.write("Error: The passwords did not match.")
            continue
        if not password.strip():
            stderr.write("Error: Blank passwords are not allowed.")
            continue
        try:
            validate_password(password, user)
        except ValidationError as error:
            stderr.write(f"Error: {'; '.join(error.messages)}")
            continue
        return password
