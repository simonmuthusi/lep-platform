from rest_framework.permissions import BasePermission, SAFE_METHODS

from core.querysets import is_lep_admin


def can_access_country(user, country):
    """Return whether an authenticated user may access an active country."""
    if not getattr(user, "is_authenticated", False):
        return False
    if not country.is_active:
        return False
    if is_lep_admin(user):
        return True
    return user.country_memberships.filter(
        country=country,
        is_active=True,
    ).exists()


def can_write_country(user, country):
    return can_access_country(user, country) and (
        is_lep_admin(user)
        or getattr(user, "role", None) in {
            "LEP_ADMIN",
            "COUNTRY_ADMIN",
            "COUNTRY_OFFICER",
        }
    )


class IsLEPAdmin(BasePermission):
    def has_permission(self, request, view):
        return is_lep_admin(request.user)


class CanManageUsers(BasePermission):
    def has_permission(self, request, view):
        return bool(
            getattr(request.user, "is_authenticated", False)
            and (
                is_lep_admin(request.user)
                or getattr(request.user, "role", None) == "COUNTRY_ADMIN"
            )
        )


class CountryRecordPermission(BasePermission):
    def has_object_permission(self, request, view, obj):
        if not can_access_country(request.user, obj.country):
            return False
        if request.method in SAFE_METHODS:
            return True
        if getattr(view, "action", None) == "transition":
            return can_write_country(request.user, obj.country)
        return is_lep_admin(request.user) or request.user.role == "COUNTRY_ADMIN"
