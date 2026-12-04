from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.roles import CREATOR_GROUP, get_role_group
from core.demo import content
from core.demo.flags import flag_png, flag_strip_png
from core.models import PublicationStatus
from geography.models import City, Continent, Country, Language
from learning.models import Category, Guide
from progress.services import start_attempt, submit_answer
from quizzes.models import Quiz

User = get_user_model()
DEMO_AUTHOR = 'geolearn_team'
# Demo learners for the leaderboard: (username, share of questions answered correctly, quizzes played).
DEMO_PLAYERS = [
    ('demo_explorer', 1.0, ['european-flags', 'world-capitals', 'asian-writing-systems']),
    ('demo_navigator', 0.6, ['european-flags', 'recognising-european-architecture']),
    ('demo_wanderer', 0.3, ['world-capitals']),
]


class Command(BaseCommand):
    help = 'Load a small, reproducible demonstration dataset (safe to run repeatedly).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--author-password',
            help=f'Password for the "{DEMO_AUTHOR}" creator account. Without it the account cannot log in.',
        )
        parser.add_argument(
            '--no-players',
            action='store_true',
            help='Do not create the demo learner accounts and their completed quiz attempts.',
        )
        parser.add_argument(
            '--refresh-images',
            action='store_true',
            help='Redraw flag and cover images even if they already exist.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        self.refresh_images = options['refresh_images']

        languages = self._seed_languages()
        countries = self._seed_countries(languages)
        city_count = self._seed_cities(countries)
        self._seed_category_descriptions()
        author = self._seed_author(options['author_password'])
        guide_count = self._seed_guides(author, countries)
        quiz_count, question_count = self._seed_quizzes(author, countries)
        if not options['no_players']:
            self._seed_players()

        self.stdout.write(self.style.SUCCESS(
            f'Demo data ready: {len(languages)} languages, {len(countries)} countries, '
            f'{city_count} cities, {guide_count} guides, {quiz_count} quizzes with {question_count} questions.'
        ))

    def _seed_languages(self):
        languages = {}
        for name, code in content.LANGUAGES:
            language, _ = Language.objects.update_or_create(code=code, defaults={'name': name})
            languages[code] = language
        return languages

    def _seed_countries(self, languages):
        continents = {continent.code: continent for continent in Continent.objects.all()}
        countries = {}
        for name, slug, iso2, iso3, continent_code, language_codes, description in content.COUNTRIES:
            country, _ = Country.objects.update_or_create(
                iso_alpha2=iso2,
                defaults={
                    'name': name,
                    'slug': slug,
                    'iso_alpha3': iso3,
                    'continent': continents[continent_code],
                    'description': description,
                },
            )
            country.languages.set([languages[code] for code in language_codes])
            self._attach_flag(country)
            countries[iso2] = country
        return countries

    def _attach_flag(self, country):
        if country.flag_image and not self.refresh_images:
            return
        png = flag_png(country.iso_alpha2)
        if png:
            country.flag_image.save(f'{country.iso_alpha2.lower()}.png', ContentFile(png), save=True)

    def _seed_cities(self, countries):
        for iso2, name, slug, is_capital, latitude, longitude, description in content.CITIES:
            City.objects.update_or_create(
                country=countries[iso2],
                slug=slug,
                defaults={
                    'name': name,
                    'is_capital': is_capital,
                    'latitude': latitude,
                    'longitude': longitude,
                    'description': description,
                },
            )
        return len(content.CITIES)

    def _seed_category_descriptions(self):
        for slug, description in content.CATEGORY_DESCRIPTIONS.items():
            Category.objects.filter(slug=slug).update(description=description)

    def _seed_author(self, password):
        author, created = User.objects.get_or_create(
            username=DEMO_AUTHOR,
            defaults={
                'email': f'{DEMO_AUTHOR}@example.com',
                'first_name': 'GeoLearn',
                'last_name': 'Team',
                'bio': 'The GeoLearn editorial team.',
            },
        )
        if password:
            author.set_password(password)
            author.save(update_fields=['password'])
        elif created:
            author.set_unusable_password()
            author.save(update_fields=['password'])
        author.groups.add(get_role_group(CREATOR_GROUP))
        return author

    def _seed_guides(self, author, countries):
        categories = {category.slug: category for category in Category.objects.all()}
        for data in content.GUIDES:
            status = data['status']
            guide, _ = Guide.objects.update_or_create(
                slug=data['slug'],
                defaults={
                    'author': author,
                    'title': data['title'],
                    'summary': data['summary'],
                    'difficulty': data['difficulty'],
                    'status': status,
                    'published_at': timezone.now() if status == PublicationStatus.PUBLISHED else None,
                },
            )
            guide.categories.set([categories[slug] for slug in data['categories']])
            guide.countries.set([countries[code] for code in data['countries']])
            self._attach_cover(guide, data.get('cover_flags'))
            self._replace_sections(guide, data['sections'])
        return len(content.GUIDES)

    def _attach_cover(self, item, flag_codes):
        if not flag_codes or (item.cover_image and not self.refresh_images):
            return
        item.image_credit = content.FLAG_IMAGE_CREDIT
        item.cover_image.save(f'{item.slug}.png', ContentFile(flag_strip_png(flag_codes)), save=True)

    def _replace_sections(self, guide, sections):
        for old in guide.sections.exclude(image=''):
            old.image.delete(save=False)
        guide.sections.all().delete()
        for order, section in enumerate(sections, start=1):
            title, body, *rest = section
            flag_code = rest[0] if rest else None
            created = guide.sections.create(order=order, title=title, body=body)
            if flag_code:
                country = Country.objects.get(iso_alpha2=flag_code)
                created.image_alt = f'Flag of {country.name}'
                created.image_credit = content.FLAG_IMAGE_CREDIT
                created.image.save(f'{guide.slug}-{flag_code.lower()}.png', ContentFile(flag_png(flag_code)), save=True)

    def _seed_quizzes(self, author, countries):
        categories = {category.slug: category for category in Category.objects.all()}
        question_count = 0
        for data in content.QUIZZES:
            status = data['status']
            quiz, _ = Quiz.objects.update_or_create(
                slug=data['slug'],
                defaults={
                    'creator': author,
                    'title': data['title'],
                    'description': data['description'],
                    'difficulty': data['difficulty'],
                    'guide': Guide.objects.filter(slug=data.get('guide')).first() if data.get('guide') else None,
                    'status': status,
                    'published_at': timezone.now() if status == PublicationStatus.PUBLISHED else None,
                },
            )
            quiz.categories.set([categories[slug] for slug in data['categories']])
            quiz.countries.set([countries[code] for code in data['countries']])
            self._attach_cover(quiz, data.get('cover_flags'))
            self._replace_questions(quiz, data['questions'])
            question_count += len(data['questions'])
        return len(content.QUIZZES), question_count

    def _replace_questions(self, quiz, questions):
        for old in quiz.questions.exclude(image=''):
            old.image.delete(save=False)
        quiz.questions.all().delete()
        for order, data in enumerate(questions, start=1):
            assert data['answer'] in data['choices'], data['text']
            question = quiz.questions.create(
                order=order,
                question_type=data.get('type', 'single_choice'),
                text=data['text'],
                explanation=data['explanation'],
                points=data.get('points', 1),
            )
            # Rotate multiple-choice answers so the correct one is not always listed first.
            texts = data['choices']
            if data.get('type') != 'true_false':
                shift = order % len(texts)
                texts = texts[shift:] + texts[:shift]
            question.choices.bulk_create([
                question.choices.model(question=question, order=position, text=text, is_correct=text == data['answer'])
                for position, text in enumerate(texts, start=1)
            ])
            if data.get('flag'):
                question.image_alt = data['alt']
                question.image_credit = content.FLAG_IMAGE_CREDIT
                question.image.save(
                    f'{quiz.slug}-{order}.png', ContentFile(flag_png(data['flag'])), save=True,
                )

    def _seed_players(self):
        """Learners who play through the real gameplay service, so results follow the normal rules.

        Accounts are only played once; they have no usable password.
        """
        for username, skill, quiz_slugs in DEMO_PLAYERS:
            player, created = User.objects.get_or_create(
                username=username,
                defaults={'email': f'{username}@example.com', 'bio': 'Demonstration learner account.'},
            )
            if created:
                player.set_unusable_password()
                player.save(update_fields=['password'])
            if player.quiz_attempts.exists():
                continue
            for slug in quiz_slugs:
                attempt, _ = start_attempt(player, Quiz.objects.get(slug=slug))
                questions = list(attempt.quiz.questions.prefetch_related('choices'))
                for index, question in enumerate(questions):
                    choices = list(question.choices.all())
                    answer_correctly = index < round(skill * len(questions))
                    choice = next(c for c in choices if c.is_correct == answer_correctly)
                    submit_answer(attempt, player, question_id=question.pk, choice_id=choice.pk)
