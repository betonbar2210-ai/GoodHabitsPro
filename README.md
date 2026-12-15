# GoodHabitsPro

Трекинг полезных привычек.

## Стек

- Python 3.14
- Django 6
- Django REST Framework
- Simple JWT
- drf-spectacular
- PostgreSQL 16
- Redis 7 + Celery (напоминания в Telegram)
- Gunicorn + Nginx
- Docker / Docker Compose
- Poetry (локальная разработка)

## Архитектура в Docker

```
Интернет
   │ :80
   ▼
┌─────────┐   proxy_pass    ┌──────────────┐        ┌────────────┐
│  nginx  │ ──────────────► │ web (gunicorn)│ ─────► │ PostgreSQL │
│         │                 │   Django      │        └────────────┘
│ статика │                 └──────┬───────┘
│  медиа  │                        │ broker
└─────────┘                        ▼
                            ┌────────────┐
                            │   redis    │
                            └─────┬──────┘
                                  │
                      ┌───────────┴───────────┐
                      ▼                       ▼
                ┌──────────┐           ┌─────────────┐
                │  celery  │           │ celery-beat  │
                └──────────┘           └─────────────┘
```

- `nginx` — единственный сервис, опубликованный наружу (порт 80).
- `web` — Django под Gunicorn, наружу не публикуется (только `expose: 8000`).
- `db`, `redis` — доступны только внутри compose-сети.
- `static_volume` / `media_volume` — общие тома для `web` и `nginx`.

### Состав сервисов (`docker-compose.yml`)

| Сервис | Образ | Назначение | Порты | Healthcheck |
|--------|-------|------------|-------|-------------|
| `nginx` | `nginx:stable-alpine` | reverse-proxy, отдача `/static/` и `/media/` | `80:80` (наружу) | `GET /healthz/` |
| `web` | `goodhabitspro` (сборка `Dockerfile`) | миграции, `collectstatic`, Django под Gunicorn (3 воркера × 2 потока) | `8000` (внутри сети) | `GET /healthz/` |
| `db` | `postgres:16` | PostgreSQL | `5432` (внутри сети) | `pg_isready` |
| `redis` | `redis:7-alpine` | брокер/backend для Celery | `6379` (внутри сети) | `redis-cli ping` |
| `celery` | `goodhabitspro` | воркер фоновых задач (напоминания в Telegram) | — | `celery inspect ping` |
| `celery-beat` | `goodhabitspro` | планировщик (`CELERY_BEAT_SCHEDULE`, раз в минуту) | — | отключён |

Все сервисы поднимаются **одной командой**:

```bash
docker compose up -d --build
```

## Локальная разработка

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

## Запуск через Docker Compose (локально)

```bash
cp .env.example .env      # и заполните значения
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

Проверка:

```bash
curl http://127.0.0.1/healthz/      # {"status": "ok"}
curl -I http://127.0.0.1/admin/
```

Полезные команды:

```bash
docker compose ps
docker compose logs -f web
docker compose exec web python manage.py migrate
docker compose down            # остановить
docker compose down -v         # остановить и удалить данные (БД тоже!)
```

> В `docker-compose.yml` значения `DATABASE_HOST=db` и `CELERY_BROKER_URL=redis://redis:6379/0`
> заданы через `environment`, поэтому они перекрывают `127.0.0.1` из `.env`.
> Менять `.env` под Docker не нужно.

## Полезные адреса

- Healthcheck: `http://127.0.0.1/healthz/`
- Админка: `http://127.0.0.1/admin/`
- Swagger UI: `http://127.0.0.1/docs/`
- ReDoc: `http://127.0.0.1/docs/redoc/`
- OpenAPI schema: `http://127.0.0.1/docs/schema/`

## Базовые API endpoints

- `POST /users/register/` — регистрация пользователя
- `POST /users/token/` — получение JWT access/refresh токенов
- `POST /users/token/refresh/` — обновление access токена
- `GET /users/` — список пользователей (только администратор)
- `GET /users/<id>/` — детальная информация о пользователе (только администратор)

## Проверка кода

```bash
poetry run python manage.py check
poetry run python manage.py test
poetry run black --check user habits telegram_bot config manage.py
poetry run isort --check-only user habits telegram_bot config manage.py
poetry run flake8 .
```

## CI/CD (`.github/workflows/ci_cd.yml`)

| Job | Когда запускается | Что делает |
|-----|-------------------|------------|
| `test` | push в `main`/`master`/`feature/2`, любой PR | `manage.py check`, проверка миграций, миграции + 18 тестов на PostgreSQL и Redis |
| `lint` | те же события | `black --check`, `isort --check-only`, `flake8` |
| `build` | push в `main`/`master`/`develop`/`feature/2` | сборка образа, smoke-тест, push в Docker Hub (`:<sha>` и `:latest`) |
| `deploy` | push в `main`/`master`/`develop`/`feature/2` | копирование `docker-compose.yml` и `nginx.conf` на ВМ, генерация `.env`, `docker pull` + `docker compose up -d --no-build`, ожидание healthcheck, `curl /healthz/` |

> `feature/2` намеренно включён в `build` и `deploy` — чтобы проверять деплой без PR.
> Помните: он публикует и разворачивает тег `latest`, то есть **перезаписывает production**.
> `develop` также деплоит после merge PR — так проверяется автодеплой домашней работы.
> Для постоянной работы с ветками сделайте отдельный staging (см. «Дальнейшие шаги»).

### Работа с PR (ветка ДЗ → `develop`)

1. Разработка ведётся в ветке (например `feature/2`).
2. Создаётся **Pull Request в `develop`** — на PR автоматически запускаются `test` и `lint`
   (workflow слушает `pull_request` на `main`, `master`, `develop`).
3. После merge в `develop` срабатывают `build` и `deploy` → образ уходит в Docker Hub
   и автоматически раскатывается на ВМ.
4. Push в `feature/2` тоже запускает `build` + `deploy` — для проверки деплоя без PR.

### Секреты GitHub (Settings → Secrets and variables → Actions)

| Секрет | Обязателен | Описание |
|--------|------------|----------|
| `DOCKER_HUB_USERNAME` | да | логин Docker Hub (только строчные буквы!) |
| `DOCKER_HUB_ACCESS_TOKEN` | да | access token Docker Hub (Read & Write) |
| `SERVER_HOST` | да | IP или домен ВМ (также попадает в `ALLOWED_HOSTS`) |
| `SERVER_USER` | да | SSH-пользователь (например `ubuntu`) |
| `SERVER_PASSWORD` | да | пароль SSH (или перейдите на `SERVER_SSH_KEY`) |
| `DATABASE_NAME` | да | имя БД для `.env` на сервере (например `goodhabits`) |
| `DATABASE_USER` | да | пользователь PostgreSQL (например `postgres`) |
| `DATABASE_PASSWORD` | да | пароль PostgreSQL |
| `SECRET_KEY` | да | Django `SECRET_KEY` (генерируется один раз) |
| `TELEGRAM_BOT_TOKEN` | нет | токен Telegram-бота; без него напоминания только логируются |

## Развёртывание на ВМ (Ubuntu 22.04/24.04)

### 1. Подготовка сервера

```bash
# обновление
sudo apt update && sudo apt upgrade -y

# Docker + compose plugin
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
newgrp docker

# проверка
docker --version && docker compose version
```

Файрвол (если включён `ufw`):

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

> Порты `5432` (PostgreSQL) и `6379` (Redis) наружу **не открывайте** — они доступны только внутри compose-сети.

### 2. Каталог проекта и `.env`

Каталог `~/goodhabitspro` и файл `.env` создаются **автоматически** на шаге `deploy`:
workflow копирует `docker-compose.yml` и `nginx/nginx.conf`, генерирует `.env` из
секретов GitHub (`DATABASE_NAME`, `DATABASE_USER`, `DATABASE_PASSWORD`, `SECRET_KEY`,
`SERVER_HOST` → `ALLOWED_HOSTS`, `TELEGRAM_BOT_TOKEN`), выставляет `chmod 600` и
запускает `docker compose up -d --no-build --remove-orphans`.

Руками на сервере нужно только при желании запустить стек без GitHub Actions.
Создайте каталог и `.env`:

```bash
mkdir -p ~/goodhabitspro
cd ~/goodhabitspro
nano .env
```

Содержимое `.env` на сервере (пример):

```dotenv
SECRET_KEY=<сгенерируйте новый>
DEBUG=False
ALLOWED_HOSTS=127.0.0.1,<IP_или_домен>
CORS_ALLOWED_ORIGINS=https://<ваш-фронтенд>
CORS_ALLOW_CREDENTIALS=True

DATABASE_NAME=goodhabits
DATABASE_USER=postgres
DATABASE_PASSWORD=<надёжный пароль>
DATABASE_HOST=db
DATABASE_PORT=5432

CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

TELEGRAM_BOT_TOKEN=<токен>

DOCKER_IMAGE=<dockerhub-username>/goodhabitspro:latest
GUNICORN_WORKERS=3
GUNICORN_THREADS=2
GUNICORN_TIMEOUT=60
```

Важно:

- `DEBUG=False` — иначе Django отдаёт traceback'и и не отдаёт статику через nginx.
- `ALLOWED_HOSTS` **обязательно** должен содержать `127.0.0.1` — по нему работает
  healthcheck контейнера `web` (иначе контейнер будет `unhealthy` и деплой упадёт).
- `SECRET_KEY`:

  ```bash
  python3 -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
  ```

- Права на файл: `chmod 600 .env`.

### 3. Первый деплой

Дальше достаточно сделать push в `main`/`master`/`develop`/`feature/2` — GitHub Actions
соберёт образ, запушит его в Docker Hub и развернёт на сервере.

После первого успешного деплоя создайте суперпользователя:

```bash
cd ~/goodhabitspro
docker compose exec web python manage.py createsuperuser
```

Проверка:

```bash
docker compose ps
curl http://127.0.0.1/healthz/
curl -I http://127.0.0.1/admin/
docker compose logs --tail=50 web
```

### 4. Обновление

```bash
git push origin main     # или develop / feature/2 — дальше всё сделает CI/CD
```

Ручное обновление на сервере:

```bash
cd ~/goodhabitspro
export DOCKER_IMAGE=<dockerhub-username>/goodhabitspro:latest
docker pull "$DOCKER_IMAGE"
docker compose up -d --no-build --remove-orphans
```

### 5. Откат на предыдущую версию

CI пушит образ с тегом коммита, поэтому откат делается так:

```bash
cd ~/goodhabitspro
export DOCKER_IMAGE=<dockerhub-username>/goodhabitspro:<sha_предыдущего_коммита>
docker pull "$DOCKER_IMAGE"
docker compose up -d --no-build --remove-orphans
```

### 6. Диагностика

| Симптом | Причина / решение |
|---------|-------------------|
| `502 Bad Gateway` | `web` не поднялся: `docker compose logs web`. Проверьте, что Gunicorn слушает `0.0.0.0:8000` |
| `web` в статусе `unhealthy` | `ALLOWED_HOSTS` без `127.0.0.1` или падают миграции |
| Статика 404 | `python manage.py collectstatic` не выполнился; проверьте `docker compose exec web ls /app/static` |
| `DisallowedHost` | добавьте IP/домен в `ALLOWED_HOSTS` в `.env`, затем `docker compose up -d` |
| `Invalid HTTP_HOST` в логах | то же самое |
| Миграции не применились | `docker compose exec web python manage.py migrate --noinput` |
| `permission denied` при `collectstatic` | том `static_volume` создан от `root`; пересоздайте: `docker compose down && docker volume rm goodhabitspro_static_volume` |
| Деплой падает на `docker compose` | на сервере старая версия: используйте `docker-compose` (v1) или обновите Docker |
| В `build` ошибка `ResourceExhausted: attempt to send message larger than max ... против 16777216` | переполнение gRPC-сообщения (16 МБ) при экспорте/импорте кэша GitHub Actions; в workflow убраны `cache-from: type=gha` и `cache-to: type=gha,mode=max` |

## Дальнейшие шаги (рекомендуется)

1. **HTTPS.** Поставить `certbot` и добавить в compose сервис на 443 либо использовать
   внешний reverse-proxy (Caddy/Traefik). После включения HTTPS добавить
   `CSRF_TRUSTED_ORIGINS=https://<домен>` и `SECURE_SSL_REDIRECT=True` в `.env`.
2. **Отдельный staging.** Для `feature/*` лучше сделать второй каталог
   (`~/goodhabitspro-staging`), второй `.env` и другой порт (`8080:80`), чтобы
   ветки не перезаписывали production-тег `latest`.
3. **SSH-ключи вместо пароля.** Сгенерировать deploy-ключ и заменить
   `SERVER_PASSWORD` на `SERVER_SSH_KEY` (безопаснее и надёжнее).
4. **Бэкапы БД.** Ежедневный `pg_dump` по cron:

   ```bash
   docker compose exec -T db pg_dump -U "$DATABASE_USER" "$DATABASE_NAME" | gzip > /backup/db-$(date +%F).sql.gz
   ```
5. **Мониторинг.** Healthcheck'и уже есть; добавьте внешний аптайм-монитор на
   `/healthz/` и алерты в Telegram.
6. **Убрать `eventlet`** из `pyproject.toml`/`requirements.txt` — он не используется
   (Celery работает на prefork, gunicorn — на gthread), а библиотека устарела.
7. **`.env` не должен попадать в git.** Он уже в `.gitignore`; проверьте, что в
   истории коммитов нет настоящих `SECRET_KEY`/токена бота — при утечке перевыпустите их.
8. **`requirements.txt` держать синхронизированным** с `poetry.lock`:
   ```bash
   poetry add <пакет>          # обновляет pyproject.toml + poetry.lock
   pip freeze > /tmp/freeze.txt  # затем вручную перенести версии в requirements.txt
   ```
9. **Переименовать workflow** `ci_cd.yml` → `ci-cd.yml` (если хочется единообразия);
   на работу это не влияет.
10. **Проверка стиля в pre-commit.** Добавить `pre-commit` с black/isort/flake8,
    чтобы CI не ловил форматирование.
