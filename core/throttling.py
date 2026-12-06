from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class ApiAnonRateThrottle(AnonRateThrottle):
    """Throttle requests made by anonymous API users."""

    scope = "anon"


class ApiUserRateThrottle(UserRateThrottle):
    """Throttle requests made by authenticated API users."""

    scope = "user"
