from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import permissions, viewsets

from user.permissions import IsOwner

from .models import GoodHabit
from .paginators import MyPagination
from .serializers import HabitSerializer


@extend_schema_view(
    list=extend_schema(
        summary="Список привычек текущего пользователя", tags=["Habits"]
    ),
    retrieve=extend_schema(summary="Получить привычку", tags=["Habits"]),
    create=extend_schema(summary="Создать привычку", tags=["Habits"]),
    update=extend_schema(summary="Полностью обновить привычку", tags=["Habits"]),
    partial_update=extend_schema(summary="Частично обновить привычку", tags=["Habits"]),
    destroy=extend_schema(summary="Удалить привычку", tags=["Habits"]),
)
class HabitViewSet(viewsets.ModelViewSet):
    """CRUD для привычек текущего пользователя."""

    serializer_class = HabitSerializer
    pagination_class = MyPagination
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        if (
            getattr(self, "swagger_fake_view", False)
            or not self.request.user.is_authenticated
        ):
            return GoodHabit.objects.none()
        return GoodHabit.objects.filter(owner=self.request.user).order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


@extend_schema_view(
    list=extend_schema(summary="Список публичных привычек", tags=["Habits"]),
    retrieve=extend_schema(summary="Получить публичную привычку", tags=["Habits"]),
)
class PublicHabitViewSet(viewsets.ReadOnlyModelViewSet):
    """Список публичных привычек (только чтение)."""

    serializer_class = HabitSerializer
    pagination_class = MyPagination
    queryset = GoodHabit.objects.filter(is_public=True).order_by("-created_at")
    permission_classes = [permissions.AllowAny]
