# GeoLearn

GeoLearn is an educational geography web platform. Users learn to recognise countries, cities, flags, architecture, languages, landscapes, infrastructure and culture through guides and interactive quizzes.

It is being built for the SoftUni Django Advanced regular exam. It uses server-rendered Django templates and has no separate frontend application.

## Tech stack

- Python 3.12+ (developed on 3.14)
- Django 6.1
- PostgreSQL 16
- django-environ for configuration
- Pillow for image uploads
- Planned: Django REST Framework, Celery + Redis

## Project structure

| App | Responsibility |
|---|---|
| `config` | Project settings, root URLs, WSGI/ASGI |
| `core` | Homepage and shared abstract models/choices (no tables) |
| `accounts` | Custom user model (extends `AbstractUser`) |
| `geography` | Continents, countries, cities |
| `learning` | Categories, guides, guide sections |
| `quizzes` | Quizzes, questions, answer choices |
| `progress` | Quiz attempts and user answers (historical results) |
| `community` | Content suggestions and creator applications |

Roles (verified creator, moderator) are Django **groups** with distinct permissions, not a custom role system.

## Local setup

### 1. Prerequisites

- Python 3.12 or newer
- PostgreSQL 14 or newer, running locally

### 2. Clone and install

```bash
git clone <repository-url> GeoLearn
cd GeoLearn
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Create the database

```bash
psql -d postgres -c "CREATE ROLE geolearn LOGIN PASSWORD 'your-password' CREATEDB;"
psql -d postgres -c "CREATE DATABASE geolearn OWNER geolearn;"
```

`CREATEDB` lets Django create the test database when tests run.

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env`:

| Variable | Description |
|---|---|
| `DEBUG` | `True` for local development |
| `SECRET_KEY` | Long random string, e.g. `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `ALLOWED_HOSTS` | Comma-separated hostnames |
| `DATABASE_URL` | `postgres://USER:PASSWORD@HOST:PORT/DBNAME` |

### 5. Migrate and run

```bash
python manage.py migrate
python manage.py setup_groups
python manage.py createsuperuser
python manage.py runserver
```

`migrate` also seeds the seven continents and the initial learning categories. `setup_groups` creates (or re-synchronises) the **Verified Creators** and **Moderators** groups with their permissions and is safe to run repeatedly.

Admin: <http://127.0.0.1:8000/admin/>

## Data model

```
Continent 1─* Country 1─* City
User *─1 Country (home_country, optional)

User 1─* Guide 1─* GuideSection        Guide *─* Country, Category
User 1─* Quiz  1─* Question 1─* Choice  Quiz  *─* Country, Category
Guide 1─* Quiz (optional)

User 1─* QuizAttempt *─1 Quiz
QuizAttempt 1─* UserAnswer *─1 Question / Choice (nullable)

User 1─* Suggestion
User 1─* CreatorApplication
```

Key design decisions:

- **Historical results are preserved.** A quiz with attempts cannot be deleted (`PROTECT`), so it is archived instead. `UserAnswer` stores a snapshot of the question text, the chosen answer, correctness and points. If a question or choice is later deleted, its reference becomes `NULL` and the history stays intact. `QuizAttempt` freezes `score` and `max_score` at completion.
- **Integrity is enforced in the database.** This covers ISO code format, coordinate ranges, at most one correct choice per question, one open attempt per user per quiz, one pending creator application per user, case-insensitive unique emails, and status/timestamp consistency.
- **Roles are groups.** Ownership rules (for example, "creators edit only their own quizzes") are enforced in views.
- **Statistics are not stored.** Totals, averages and leaderboards are aggregated from attempts.

## Status

Day 1 covers the database foundation: project setup, PostgreSQL, data models, migrations, seed data, permission groups and Django Admin.
