from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .permissions import CanManageUsers
from .serializers import CreateUserSerializer, ManagedUserSerializer, ResetPasswordSerializer, UpdateUserSerializer


def managed_user(user_id):
    user = get_object_or_404(User.objects.select_for_update(), pk=user_id)
    if user.role == User.Role.ADMIN or user.is_superuser or user.is_staff:
        raise PermissionDenied("Administrator accounts are protected.")
    return user


class UserListView(APIView):
    permission_classes = (CanManageUsers,)

    def get(self, request):
        users = User.objects.order_by("username", "id")
        return Response(ManagedUserSerializer(users, many=True).data)

    def post(self, request):
        serializer = CreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = User.objects.create_user(**serializer.validated_data)
        except IntegrityError as exc:
            raise ValidationError({"username": "This username is already in use."}) from exc
        return Response(ManagedUserSerializer(user).data, status=status.HTTP_201_CREATED)


class UserDetailView(APIView):
    permission_classes = (CanManageUsers,)

    @transaction.atomic
    def patch(self, request, user_id):
        user = managed_user(user_id)
        serializer = UpdateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            setattr(user, field, value)
        user.save(update_fields=list(serializer.validated_data))
        if not user.is_active:
            Token.objects.filter(user=user).delete()
        return Response(ManagedUserSerializer(user).data)


class ResetPasswordView(APIView):
    permission_classes = (CanManageUsers,)

    @transaction.atomic
    def post(self, request, user_id):
        user = managed_user(user_id)
        serializer = ResetPasswordSerializer(data=request.data, context={"user": user})
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data["password"])
        user.save(update_fields=["password"])
        Token.objects.filter(user=user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
