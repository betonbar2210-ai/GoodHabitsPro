from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError
from rest_framework import serializers

from user.models import User


class UniqueEmailMixin:
    """Проверяет, что email ещё не занят (без учёта регистра)."""

    def validate_email(self, value):
        queryset = User.objects.filter(email__iexact=value)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError(
                "Пользователь с таким email уже существует."
            )
        return value


class UserSerializer(UniqueEmailMixin, serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "is_active")
        read_only_fields = ("id", "is_active")


class UserRegisterSerializer(UniqueEmailMixin, serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ("id", "email", "password")
        read_only_fields = ("id",)

    def create(self, validated_data):
        try:
            return User.objects.create_user(**validated_data)
        except IntegrityError as error:
            raise serializers.ValidationError(
                {"email": "Пользователь с таким email уже существует."}
            ) from error


class TelegramConnectSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("tg_chat_id",)
        extra_kwargs = {
            "tg_chat_id": {"required": True, "allow_null": True},
        }
