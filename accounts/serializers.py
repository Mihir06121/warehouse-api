from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "role")


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=1024, trim_whitespace=False, write_only=True)


MANAGED_ROLES = (User.Role.AUDITOR, User.Role.TECHNICIAN)


class ManagedUserSerializer(UserSerializer):
    class Meta(UserSerializer.Meta):
        fields = (*UserSerializer.Meta.fields, "is_active")


class CreateUserSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150, validators=[UnicodeUsernameValidator()])
    role = serializers.ChoiceField(choices=MANAGED_ROLES)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)

    def validate(self, data):
        data["username"] = User.normalize_username(data["username"])
        if User.objects.filter(username__iexact=data["username"]).exists():
            raise serializers.ValidationError({"username": "This username is already in use."})
        check_password(data["password"], User(username=data["username"]))
        return data


class UpdateUserSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=MANAGED_ROLES, required=False)
    is_active = serializers.BooleanField(required=False)

    def validate(self, data):
        if not data:
            raise serializers.ValidationError("Provide a role or access status.")
        return data


class ResetPasswordSerializer(serializers.Serializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)

    def validate(self, data):
        check_password(data["password"], self.context["user"])
        return data


def check_password(password, user):
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError({"password": exc.messages}) from exc
