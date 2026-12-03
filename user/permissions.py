from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOwner(BasePermission):
    """Доступ разрешён только владельцу объекта."""

    message = "Вы не являетесь владельцем этой привычки."

    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user
