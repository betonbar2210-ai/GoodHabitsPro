# GoodHabitsPro

Трекинг полезных привычек.

## Стек

- Python 3.14+
- Django 6
- Django REST Framework
- Simple JWT
- drf-spectacular
- PostgreSQL
- Poetry

## Быстрый старт

1. Установите зависимости:

   ```bash
   poetry install
   ```

2. Создайте файл `.env` на основе `.env.example` и заполните значения.

3. Примените миграции:

   ```bash
   poetry run python manage.py migrate
   ```

4. Создайте суперпользователя:

   ```bash
   poetry run python manage.py createsuperuser
   ```

5. Запустите сервер разработки:

   ```bash
   poetry run python manage.py runserver
   ```

## Полезные адреса

- Админка: `http://127.0.0.1:8000/admin/`
- Swagger UI: `http://127.0.0.1:8000/docs/`
- ReDoc: `http://127.0.0.1:8000/docs/redoc/`
- OpenAPI schema: `http://127.0.0.1:8000/docs/schema/`

## Базовые API endpoints

- `POST /users/register/` — регистрация пользователя
- `POST /users/token/` — получение JWT access/refresh токенов
- `POST /users/token/refresh/` — обновление access токена
- `GET /users/` — список пользователей (только администратор)
- `GET /users/<id>/` — детальная информация о пользователе (только администратор)

## Проверка

```bash
poetry run python manage.py check
poetry run python manage.py test
```
