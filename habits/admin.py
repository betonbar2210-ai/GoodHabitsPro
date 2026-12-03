from django.contrib import admin

from habits.models import GoodHabit


@admin.register(GoodHabit)
class GoodHabitAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "owner",
        "place",
        "action",
        "time_action",
        "is_pleasant",
        "related_habit",
        "periodicity",
        "reward",
        "execution_time",
        "is_public",
    )
    list_filter = ("is_public", "is_pleasant")

    def save_model(self, request, obj, form, change):
        if not obj.owner_id:
            obj.owner = request.user
        super().save_model(request, obj, form, change)
