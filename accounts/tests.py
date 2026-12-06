import pytest

from accounts.models import User


@pytest.mark.django_db
def test_superuser_is_created_as_lep_admin():
    user = User.objects.create_superuser(
        username="global-admin",
        email="admin@example.test",
        password="safe-test-password-872!",
    )

    assert user.role == User.Role.LEP_ADMIN
    assert user.is_staff
    assert user.is_superuser
