from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from rest_framework import status
from rest_framework.test import APITestCase

from habits.models import GoodHabit

User = get_user_model()


class GoodHabitValidationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="user@example.com", password="pass12345"
        )

    def _habit(self, **kwargs):
        data = {
            "owner": self.user,
            "name": "Тестовая привычка",
            "place": "Дом",
            "action": "Пить воду",
            "time_action": "08:00:00",
            "is_pleasant": False,
            "periodicity": 1,
            "reward": "Конфета",
            "execution_time": 60,
            "is_public": False,
        }
        data.update(kwargs)
        return GoodHabit(**data)

    def test_execution_time_cannot_exceed_120_seconds(self):
        habit = self._habit(execution_time=121, reward="Чай")
        with self.assertRaises(ValidationError) as ctx:
            habit.clean()
        self.assertIn("execution_time", ctx.exception.message_dict)

    def test_periodicity_must_be_between_1_and_7(self):
        habit_low = self._habit(periodicity=0)
        habit_high = self._habit(periodicity=8)

        with self.assertRaises(ValidationError) as ctx_low:
            habit_low.clean()
        with self.assertRaises(ValidationError) as ctx_high:
            habit_high.clean()

        self.assertIn("periodicity", ctx_low.exception.message_dict)
        self.assertIn("periodicity", ctx_high.exception.message_dict)

    def test_pleasant_habit_cannot_have_reward(self):
        habit = self._habit(is_pleasant=True, reward="Конфета", related_habit=None)
        with self.assertRaises(ValidationError) as ctx:
            habit.clean()
        self.assertIn("reward", ctx.exception.message_dict)

    def test_pleasant_habit_cannot_have_related_habit(self):
        pleasant = GoodHabit.objects.create(
            owner=self.user,
            name="Приятная",
            place="Ванна",
            action="Принять ванну",
            time_action="21:00:00",
            is_pleasant=True,
            periodicity=1,
            execution_time=120,
        )
        habit = self._habit(is_pleasant=True, reward=None, related_habit=pleasant)

        with self.assertRaises(ValidationError) as ctx:
            habit.clean()
        self.assertIn("related_habit", ctx.exception.message_dict)

    def test_reward_and_related_habit_cannot_be_set_together(self):
        pleasant = GoodHabit.objects.create(
            owner=self.user,
            name="Приятная",
            place="Ванна",
            action="Принять ванну",
            time_action="21:00:00",
            is_pleasant=True,
            periodicity=1,
            execution_time=120,
        )
        habit = self._habit(reward="Десерт", related_habit=pleasant)

        with self.assertRaises(ValidationError) as ctx:
            habit.clean()
        self.assertIn("non_field_errors", ctx.exception.message_dict)

    def test_related_habit_must_be_pleasant(self):
        not_pleasant = GoodHabit.objects.create(
            owner=self.user,
            name="Полезная",
            place="Улица",
            action="Гулять",
            time_action="20:00:00",
            is_pleasant=False,
            periodicity=1,
            reward="Чай",
            execution_time=120,
        )
        habit = self._habit(reward=None, related_habit=not_pleasant)

        with self.assertRaises(ValidationError) as ctx:
            habit.clean()
        self.assertIn("related_habit", ctx.exception.message_dict)


class HabitAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="user@example.com", password="pass12345"
        )
        self.other_user = User.objects.create_user(
            email="other@example.com", password="pass12345"
        )
        self.habits_url = "/habits/"
        self.public_habits_url = "/public-habits/"

    def _habit_payload(self, **kwargs):
        data = {
            "name": "Утренняя привычка",
            "place": "Дом",
            "action": "Зарядка",
            "time_action": "07:30:00",
            "is_pleasant": False,
            "periodicity": 1,
            "reward": "Смузи",
            "execution_time": 120,
            "is_public": False,
        }
        data.update(kwargs)
        return data

    def test_create_habit_sets_owner(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            self.habits_url, self._habit_payload(), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        habit = GoodHabit.objects.get(id=response.data["id"])
        self.assertEqual(habit.owner, self.user)

    def test_user_sees_only_own_habits(self):
        GoodHabit.objects.create(
            owner=self.user,
            name="Моя",
            place="Дом",
            action="Читать",
            time_action="09:00:00",
            periodicity=1,
            reward="Чай",
            execution_time=60,
        )
        GoodHabit.objects.create(
            owner=self.other_user,
            name="Чужая",
            place="Офис",
            action="Гулять",
            time_action="10:00:00",
            periodicity=1,
            reward="Кофе",
            execution_time=60,
        )

        self.client.force_authenticate(self.user)
        response = self.client.get(self.habits_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Моя")

    def test_user_cannot_retrieve_other_users_habit(self):
        other_habit = GoodHabit.objects.create(
            owner=self.other_user,
            name="Чужая",
            place="Офис",
            action="Гулять",
            time_action="10:00:00",
            periodicity=1,
            reward="Кофе",
            execution_time=60,
        )

        self.client.force_authenticate(self.user)
        response = self.client.get(f"{self.habits_url}{other_habit.id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_user_cannot_update_or_delete_other_users_habit(self):
        other_habit = GoodHabit.objects.create(
            owner=self.other_user,
            name="Чужая",
            place="Офис",
            action="Гулять",
            time_action="10:00:00",
            periodicity=1,
            reward="Кофе",
            execution_time=60,
        )

        self.client.force_authenticate(self.user)
        patch_response = self.client.patch(
            f"{self.habits_url}{other_habit.id}/", {"action": "Бегать"}, format="json"
        )
        delete_response = self.client.delete(f"{self.habits_url}{other_habit.id}/")

        self.assertEqual(patch_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(delete_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(GoodHabit.objects.filter(id=other_habit.id).exists())

    def test_public_habits_are_read_only(self):
        public_habit = GoodHabit.objects.create(
            owner=self.other_user,
            name="Публичная",
            place="Парк",
            action="Бег",
            time_action="07:00:00",
            periodicity=1,
            reward="Вода",
            execution_time=100,
            is_public=True,
        )
        GoodHabit.objects.create(
            owner=self.other_user,
            name="Приватная",
            place="Дом",
            action="Чтение",
            time_action="22:00:00",
            periodicity=1,
            reward="Чай",
            execution_time=60,
            is_public=False,
        )

        response = self.client.get(self.public_habits_url)
        create_response = self.client.post(
            self.public_habits_url, self._habit_payload(), format="json"
        )
        update_response = self.client.patch(
            f"{self.public_habits_url}{public_habit.id}/",
            {"action": "Ходьба"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], public_habit.id)
        self.assertEqual(
            create_response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
        )
        self.assertEqual(
            update_response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
        )

    def test_habits_list_is_paginated_by_5(self):
        for i in range(6):
            GoodHabit.objects.create(
                owner=self.user,
                name=f"Привычка {i}",
                place="Дом",
                action=f"Действие {i}",
                time_action="08:00:00",
                periodicity=1,
                reward="Чай",
                execution_time=60,
            )

        self.client.force_authenticate(self.user)
        response = self.client.get(self.habits_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 6)
        self.assertEqual(len(response.data["results"]), 5)
