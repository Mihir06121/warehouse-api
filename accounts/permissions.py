from rest_framework.permissions import BasePermission

from .models import User


class RolePermission(BasePermission):
    roles = ()

    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.role in self.roles)


class CanOperateStock(RolePermission):
    roles = (User.Role.ADMIN, User.Role.TECHNICIAN)


class CanViewDashboard(RolePermission):
    roles = (User.Role.ADMIN, User.Role.AUDITOR)


class CanManageUsers(RolePermission):
    roles = (User.Role.ADMIN,)
