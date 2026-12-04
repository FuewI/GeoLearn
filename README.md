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

This creates 17 languages, 15 countries with flags, 25 cities, category descriptions, four guides and five quizzes (25 questions) by the `geolearn_team` creator account. Three guides and four quizzes are published; one guide and one quiz ("European Road Infrastructure") are pending review. Three demo learners (`demo_explorer`, `demo_navigator`, `demo_wanderer`, no usable password) complete a few quizzes through the normal gameplay code so the leaderboard and statistics have data; skip them with `--no-players`. It is safe to run repeatedly. Flag images (including the flag-recognition question images) are drawn by the command from the official flag designs, so no third-party image licences apply. Countries without a drawn flag (China, South Korea) show the emoji fallback.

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
  └──── any owner edit to non-draft content (guide, section, quiz, question or choices)
```

The rules live once in `core/moderation.py` and are used by both guides (`learning/services.py`) and quizzes (`quizzes/services.py`).

- Creators manage only their own guides, sections, quizzes and questions. Other creators' content returns 404, even when the URL is changed by hand.
- A guide needs at least one section and one category before it can be submitted.
- A quiz needs at least one category and at least one question, and every question must have valid answer choices and an explanation. The same check runs again when a moderator approves, so content changed in the admin cannot be published while invalid.
- Moderators review pending guides and quizzes at `/moderation/guides/` (guide page or quiz preview), or with the Django Admin actions. The status field itself is read-only everywhere.
- Moderators cannot approve their own content.
- Images (flags, city photos, guide covers, section images) are validated as real images, limited in size (flags 1 MB, avatars 2 MB, content 5 MB) and stored under `media/<type>/`. Educational images require a credit (author and licence) and section images require alt text.

## Quizzes

One question engine covers every topic. Flag, architecture, writing-system, capital and road questions are all the same `Question` model; a topic is expressed through the quiz's categories and an optional question image, not through separate models.

- **Answer formats:** multiple choice (2–4 choices) and true/false (exactly 2 choices), both stored as `Choice` rows with exactly one correct answer.
- **Choices are edited together with their question** in an inline formset (`quizzes/forms.py: ChoiceFormSet`). The formset validates the whole collection (count, no empty or duplicate answers, exactly one correct) and saves the question and its choices in one transaction. Choice ids are only looked up among the question's own choices, so a tampered id is rejected. The admin uses the same formset.
- **Every question has an explanation**, shown to players after every answer, on the results page and in the creator preview.
- **The public quiz page never shows questions or answers.** Creators and moderators use the preview page (`/creator/quizzes/<slug>/preview/`) to see answers and explanations.
- **Historical results:** a quiz that has been played cannot be deleted (`QuizAttempt.quiz` is `PROTECT`; the delete page explains this). Each `UserAnswer` stores a snapshot (question text and position, chosen and correct answer, explanation, points awarded and possible), so results stay complete after a question is edited or deleted.
- **Images:** quiz covers and question images accept JPG, PNG or WebP up to 5 MB. Question images need alt text (which should not give the answer away) and a credit.

## Gameplay, scoring and progress

All rules live in `progress/services.py`; views only call them.

- **Starting** (`POST /quizzes/<slug>/start/`, login required): only published quizzes with valid content. A user has at most one unfinished attempt per quiz (database constraint), so a double-clicked Start button resumes the same attempt. A completed quiz can be replayed with a new attempt.
- **Playing** (`/play/<attempt>/`): the URL names the attempt, never a question. The server always serves the first unanswered question, so questions cannot be skipped. The page contains only choice ids and texts; correctness is never sent to the browser.
- **Answering**: the attempt row is locked (`select_for_update`) while the answer is checked and saved. The server checks the owner, that the attempt is in progress, that the quiz is published, that the posted question is the current one, and that the choice belongs to it. Correctness and points come from the database. `UNIQUE(attempt, question)` is the last line of defence against duplicates. After saving, the browser is redirected to a feedback page (Post/Redirect/Get), so refreshing never resubmits.
- **Scoring**: a correct answer earns the question's points; a wrong one earns 0. No negative points, time bonuses or multipliers. The attempt score is recalculated from its stored answers.
- **Completion**: after the last answer the attempt is marked completed in the same transaction. `complete_attempt()` is idempotent. Later submissions are refused.
- **If a quiz is edited during an attempt**, it goes back to Draft and the attempt pauses (the answers so far are kept) until the quiz is published again.
- **Results** (`/attempts/<id>/results/`): visible to the attempt's owner and to users with `progress.view_quizattempt` (administrators); everyone else gets 404.
- **Statistics** (`/progress/`) and **history** (`/progress/history/`) are calculated with ORM aggregation from completed attempts only; nothing is stored twice.
- **Leaderboard** (`/leaderboard/`): points are the sum of each user's *best* score per quiz, so replaying an easy quiz cannot inflate them. One query finds the best attempts with `NOT EXISTS`, groups them by user and ranks them with a `RANK()` window function (ties share a rank).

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
| `/quizzes/`, `/quizzes/<slug>/` | Published quizzes (search, filters, sort), quiz detail |
| `/creator/` | Creator dashboard: guides and quizzes, filter by status, submit for review |
| `/creator/quizzes/new/` | New quiz |
| `/creator/quizzes/<slug>/questions/` | Question management (add, edit, delete, submit) |
| `/creator/quizzes/<slug>/preview/` | Quiz preview with answers (creator and moderators) |
| `/moderation/guides/` | Moderator queue for guides and quizzes |
| `/quizzes/<slug>/start/` | Start or resume a quiz (POST) |
| `/play/<attempt>/` | Current question; answers are POSTed here |
| `/play/<attempt>/answers/<answer>/` | Feedback with the explanation |
| `/attempts/<attempt>/results/` | Results with question-by-question review |
| `/progress/`, `/progress/history/` | Learning dashboard, quiz history (filter, sort) |
| `/leaderboard/` | Global leaderboard |

## Status

- **Day 1:** database foundation (project setup, PostgreSQL, data models, migrations, seed data, Django Admin).
- **Day 2:** authentication, profiles, roles and permissions, creator applications with moderation, base templates, tests.
- **Day 3:** geography exploration, categories, guides with sections, creator dashboard and guide CRUD, publication workflow, image handling, demonstration data.
- **Day 4:** quiz creation and management: public quiz list and detail, quiz CRUD, questions with inline answer-choice formsets, creator preview, shared moderation workflow for guides and quizzes, demonstration quizzes.
- **Day 5:** quiz gameplay with educational feedback, scoring, results, learning dashboard, quiz history and leaderboard.
