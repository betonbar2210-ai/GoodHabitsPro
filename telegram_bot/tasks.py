from celery import shared_task
from django.utils import timezone

from habits.models import GoodHabit
from telegram_bot.services import send_telegram_message


@shared_task
def send_habit_reminders():
    """Отправляет напоминания о привычках, которые нужно выполнить сейчас."""
    now = timezone.localtime()
    today = now.date()

    habits = (
        GoodHabit.objects.select_related("owner", "related_habit")
        .filter(
            owner__is_active=True,
            owner__tg_chat_id__isnull=False,
            time_action__hour=now.hour,
            time_action__minute=now.minute,
        )
        .exclude(owner__tg_chat_id="")
    )

    sent_count = 0

    for habit in habits:
        if habit.last_reminded_at:
            days_passed = (
                today - timezone.localtime(habit.last_reminded_at).date()
            ).days
            if days_passed < habit.periodicity:
                continue

        text = build_reminder_text(habit)
        if send_telegram_message(habit.owner.tg_chat_id, text):
            habit.last_reminded_at = now
            habit.save(update_fields=["last_reminded_at"])
            sent_count += 1

    return f"Отправлено напоминаний: {sent_count}"


def build_reminder_text(habit):
    text = (
        f"Напоминание о привычке: я буду {habit.action} "
        f"в {habit.time_action.strftime('%H:%M')} в {habit.place}."
    )

    if habit.reward:
        text += f" Вознаграждение: {habit.reward}."
    elif habit.related_habit:
        text += f" Приятная привычка: {habit.related_habit.action}."

    return text
