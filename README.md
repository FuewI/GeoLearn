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
python manage.py createsuperuser
python manage.py runserver
```

`migrate` also:

- seeds the seven continents and the initial learning categories;
- creates the **Creator** and **Moderator** groups with their permissions. This runs automatically after every `migrate`; `python manage.py setup_groups` re-synchronises them manually and is safe to run repeatedly.

Site: <http://127.0.0.1:8000/> · Admin: <http://127.0.0.1:8000/admin/>

### 6. Load demonstration data (optional)

```bash
python manage.py seed_demo --author-password "choose-a-password"
```

This creates 17 languages, 15 countries with flags, 25 cities, category descriptions and four guides by the `geolearn_team` creator account: three published and one pending review. It is safe to run repeatedly. Flag images are drawn by the command from the official flag designs, so no third-party image licences apply. Countries without a drawn flag (China, South Korea) show the emoji fallback.

### 7. Run the tests

```bash
python manage.py test
```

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

## Roles and permissions

| Role | How it is assigned | Can do |
|---|---|---|
| Learner | Every registered user | Take quizzes, manage own profile, apply to become a creator |
| Creator | Approved creator application | Create and manage own guides and quizzes, submit them for moderation |
| Moderator | Added to the *Moderator* group by an administrator | Review creator applications, suggestions and educational content |
| Administrator | Superuser | Full access through Django Admin |

Permission definitions live in `accounts/roles.py`.

### Creator applications

- A user can have only one pending application, enforced in the view and by a database constraint. Existing creators cannot apply, and rejected users may apply again.
- Every approval or rejection goes through `community.services.review_creator_application`. It checks the reviewer's permission, locks the application row, records the reviewer and timestamp, and adds the applicant to the Creator group in the same transaction.
- Moderators review applications at `/community/moderation/applications/`. Administrators can also use the Approve/Reject actions in Django Admin; the status field there is read-only so it cannot be changed without updating the group.
- To use Django Admin, a moderator also needs **Staff status** (`is_staff`). The moderation pages work without it.

## Educational content workflow

```
Draft ──submit──> Pending review ──approve──> Published
  ^                     │                         │
  │                     └──reject──> Rejected <───┘ (unpublish)
  └──── any owner edit to a non-draft guide or its sections
```

- Creators manage only their own guides and sections. Other creators' content returns 404, even when the URL is changed by hand.
- A guide needs at least one section and one category before it can be submitted.
- Moderators approve or reject from the guide page (`/moderation/guides/`) or with the Django Admin actions; the status field itself is read-only everywhere.
- Moderators cannot approve their own guides.
- Images (flags, city photos, guide covers, section images) are validated as real images, limited in size (flags 1 MB, avatars 2 MB, content 5 MB) and stored under `media/<type>/`. Educational images require a credit (author and licence) and section images require alt text.

## Main URLs

| URL | Page |
|---|---|
| `/` | Homepage |
| `/accounts/register/`, `/accounts/login/` | Sign up, log in (logout is POST-only) |
| `/accounts/profile/`, `/accounts/profile/edit/` | Own profile, edit profile |
| `/accounts/users/<username>/` | Public profile |
| `/community/creator/apply/` | Creator application |
| `/community/creator/applications/` | Own application history |
| `/community/moderation/applications/` | Moderator queue for creator applications |
| `/countries/`, `/countries/<slug>/` | Country list (search, continent filter, sort), country detail |
| `/countries/<country>/cities/<city>/` | City detail |
| `/categories/`, `/categories/<slug>/` | Learning categories |
| `/guides/`, `/guides/<slug>/` | Published guides (search, filters, sort), guide detail |
| `/creator/` | Creator dashboard: guides, sections, submit for review |
| `/moderation/guides/` | Moderator queue for guides |

## Status

- **Day 1:** database foundation (project setup, PostgreSQL, data models, migrations, seed data, Django Admin).
- **Day 2:** authentication, profiles, roles and permissions, creator applications with moderation, base templates, tests.
- **Day 3:** geography exploration, categories, guides with sections, creator dashboard and guide CRUD, publication workflow, image handling, demonstration data.
