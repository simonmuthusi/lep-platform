from django.db import models


def is_lep_admin(user):
    """Return whether an authenticated user has LEP admin privileges."""
    return bool(
        getattr(user, "is_authenticated", False)
        and (
            getattr(user, "role", None) == "LEP_ADMIN"
            or getattr(user, "is_superuser", False)
        )
    )


class TenantQuerySet(models.QuerySet):
    """Query helpers for filtering records by active tenant access."""

    def for_user(self, user, country_lookup="country"):
        """Limit records to active tenants the user may access.

        LEP admins see all active records; other authenticated users see only
        records associated with one of their active memberships.
        """
        if not getattr(user, "is_authenticated", False):
            return self.none()

        prefix = f"{country_lookup}__" if country_lookup else ""
        active_filter = {f"{prefix}is_active": True}
        if is_lep_admin(user):
            return self.filter(**active_filter)

        return self.filter(
            **{
                f"{prefix}memberships__user": user,
                f"{prefix}memberships__is_active": True,
                **active_filter,
            }
        ).distinct()
