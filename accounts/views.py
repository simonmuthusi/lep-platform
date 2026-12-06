from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework.response import Response

from accounts.models import User
from accounts.serializers import ManagedUserCreateSerializer, UserReadSerializer
from core.permissions import CanManageUsers
from core.querysets import is_lep_admin


class UserManagementListCreateAPIView(generics.ListCreateAPIView):
    """List and create users within the current manager's scope."""

    permission_classes = (IsAuthenticated, CanManageUsers)
    serializer_class = UserReadSerializer

    def get_queryset(self):
        """Return all users for LEP admins or only users in managed countries."""
        users = User.objects.all().order_by("username")
        if is_lep_admin(self.request.user):
            return users

        country_ids = self.request.user.country_memberships.filter(
            is_active=True,
            country__is_active=True,
        ).values_list("country_id", flat=True)
        return users.filter(
            country_memberships__country_id__in=country_ids,
            country_memberships__is_active=True,
            country_memberships__country__is_active=True,
        ).distinct()

    def get_serializer_class(self):
        """Use the creation serializer for POST requests and the read serializer otherwise."""
        if self.request.method == "POST":
            return ManagedUserCreateSerializer
        return UserReadSerializer

    def create(self, request, *args, **kwargs):
        """Validate and create a managed user, then return its read representation."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserReadSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )
