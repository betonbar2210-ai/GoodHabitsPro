from rest_framework.routers import DefaultRouter

from .apps import HabitsConfig
from .views import HabitViewSet, PublicHabitViewSet

app_name = HabitsConfig.name

router = DefaultRouter()
router.register(r"habits", HabitViewSet, basename="habits")
router.register(r"public-habits", PublicHabitViewSet, basename="public_habits")

urlpatterns = [] + router.urls
