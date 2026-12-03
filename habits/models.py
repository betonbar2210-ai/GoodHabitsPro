from django.db import models
from django.core.exceptions import ValidationError
from django.conf import settings


# Create your models here.
class GoodHabit(models.Model):
    name = models.CharField(max_length=255, verbose_name="Название привычки")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="good_habits",
        verbose_name="Владелец",
    )

    place = models.CharField(max_length=255, verbose_name="Место")
    action = models.CharField(max_length=255, verbose_name="Действие")
    time_action = models.TimeField(verbose_name="Время выполнения")
    is_pleasant = models.BooleanField(
        default=False, verbose_name="Признак приятной привычки"
    )
    related_habit = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Связанная привычка",
    )
    periodicity = models.PositiveIntegerField(
        default=1, verbose_name="Периодичность (дни)"
    )
    reward = models.TextField(null=True, blank=True, verbose_name="Вознаграждение")
    execution_time = models.PositiveIntegerField(
        verbose_name="Время на выполнение (секунды)"
    )
    is_public = models.BooleanField(default=False, verbose_name="Признак публичности")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_reminded_at = models.DateTimeField(
        null=True, blank=True, verbose_name="Последнее напоминание"
    )

    class Meta:
        verbose_name = "Привычка"
        verbose_name_plural = "Привычки"

    def __str__(self):
        return f"{self.action} в {self.place} в {self.time_action}"

    def clean(self):
        errors = {}

        # Правило 1: время выполнения ≤ 120 секунд
        if self.execution_time is not None and self.execution_time > 120:
            errors["execution_time"] = "Время выполнения не может превышать 120 секунд"

        # Правило 2: периодичность 1–7 дней
        if self.periodicity is not None and not (1 <= self.periodicity <= 7):
            errors["periodicity"] = "Периодичность должна быть от 1 до 7 дней"

        # Правило 3: приятная привычка не может иметь вознаграждения или связанной привычки
        if self.is_pleasant:
            if self.reward:
                errors["reward"] = "Приятная привычка не может иметь вознаграждения"
            if self.related_habit_id:
                errors["related_habit"] = (
                    "Приятная привычка не может иметь связанной привычки"
                )

        # Правило 4: нельзя одновременно указать вознаграждение и связанную привычку
        if self.reward and self.related_habit_id:
            errors["non_field_errors"] = (
                "Нельзя одновременно указать вознаграждение и связанную привычку"
            )

        # Правило 5: связанная привычка должна быть приятной
        if (
            self.related_habit_id
            and self.related_habit
            and not self.related_habit.is_pleasant
        ):
            errors["related_habit"] = "Связанная привычка должна быть приятной"

        if errors:
            raise ValidationError(errors)
