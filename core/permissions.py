
from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import StakeholderUser


class _HasRole(BasePermission):
    allowed_roles = ()

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.role in self.allowed_roles
        )


class IsCoopMember(_HasRole):
    allowed_roles = (StakeholderUser.Role.COOP_MEMBER,)


class IsRegionalAuditor(_HasRole):
    allowed_roles = (StakeholderUser.Role.REGIONAL_AUDITOR,)


class IsNationalAdmin(_HasRole):
    allowed_roles = (StakeholderUser.Role.NATIONAL_ADMIN,)


class IsStakeholder(BasePermission):
    allowed_roles = (
        StakeholderUser.Role.COOP_MEMBER,
        StakeholderUser.Role.REGIONAL_AUDITOR,
        StakeholderUser.Role.NATIONAL_ADMIN,
    )

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.role in self.allowed_roles
        )


class IsAdminOrReadOnly(IsStakeholder):

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False

        if request.method in SAFE_METHODS:
            return True

        return request.user.role == StakeholderUser.Role.NATIONAL_ADMIN


class IsLotOwnerOrAdminOrAuditor(IsStakeholder):

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False

        if request.method in SAFE_METHODS:
            return True

        return request.user.role in (
            StakeholderUser.Role.COOP_MEMBER,
            StakeholderUser.Role.NATIONAL_ADMIN,
        )

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        if request.user.role == StakeholderUser.Role.NATIONAL_ADMIN:
            return True

        return (
            request.user.role == StakeholderUser.Role.COOP_MEMBER
            and obj.owner_id == request.user.id
        )

class IsAuditorOrNationalAdmin(_HasRole):
    """
    Allows only regional auditors and national administrators
    to validate Human-in-the-Loop decisions.
    """

    allowed_roles = (
        StakeholderUser.Role.REGIONAL_AUDITOR,
        StakeholderUser.Role.NATIONAL_ADMIN,
    )

