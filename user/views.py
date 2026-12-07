from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, viewsets
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated

from user.models import User
from user.serializers import (
    TelegramConnectSerializer,
    UserRegisterSerializer,
    UserSerializer,
)


@extend_schema_view(
    list=extend_schema(summary="Список пользователей (admin)", tags=["Users"]),
    retrieve=extend_schema(summary="Получить пользователя (admin)", tags=["Users"]),
    create=extend_schema(summary="Создать пользователя (admin)", tags=["Users"]),
    update=extend_schema(summary="Обновить пользователя (admin)", tags=["Users"]),
    partial_update=extend_schema(
        summary="Частично обновить пользователя (admin)", tags=["Users"]
    ),
    destroy=extend_schema(summary="Удалить пользователя (admin)", tags=["Users"]),
)
class UserViewSet(viewsets.ModelViewSet):
    """Административное управление пользователями."""

    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]
    lookup_value_regex = r"\d+"

    def get_queryset(self):
        return User.objects.all().order_by("id")


@extend_schema(summary="Регистрация пользователя", tags=["Users"])
class UserRegisterAPIView(generics.CreateAPIView):
    """Регистрация нового пользователя."""

    serializer_class = UserRegisterSerializer
    permission_classes = [AllowAny]


@extend_schema(
    summary="Привязать/отвязать Telegram chat_id",
    tags=["Users"],
    description="Устанавливает tg_chat_id текущего пользователя для получения напоминаний.",
)
class TelegramConnectAPIView(generics.UpdateAPIView):
    """Привязка Telegram chat_id к текущему пользователю."""

    serializer_class = TelegramConnectSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["patch"]

    def get_object(self):
        return self.request.user
