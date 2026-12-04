import shutil
import tempfile
from io import BytesIO

from PIL import Image
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.roles import CREATOR_GROUP, MODERATOR_GROUP, get_role_group
from core.models import PublicationStatus
from geography.models import Continent, Country
from learning.models import Category, Guide
from progress.models import QuizAttempt

from .models import Choice, Question, QuestionType, Quiz
from .services import review_quiz

User = get_user_model()
PASSWORD = 'test-pass-123'


def make_user(username, *groups):
    user = User.objects.create_user(username, f'{username}@example.com', PASSWORD)
    for group in groups:
        user.groups.add(get_role_group(group))
    return user


def make_quiz(creator, title, *, status=PublicationStatus.DRAFT, questions=1, **fields):
    quiz = Quiz.objects.create(
        creator=creator,
        title=title,
        description='A short description of this quiz.',
        status=status,
        published_at=timezone.now() if status == PublicationStatus.PUBLISHED else None,
        **fields,
    )
    quiz.categories.add(Category.objects.get(slug='flags'))
    for order in range(1, questions + 1):
        add_question(quiz, order)
    return quiz


def add_question(quiz, order, choices=('Germany', 'Belgium', 'Austria'), correct='Germany'):
    question = Question.objects.create(
        quiz=quiz,
        order=order,
        text=f'Question number {order}?',
        explanation='Germany has black, red and gold horizontal bands.',
    )
    for position, text in enumerate(choices, start=1):
        Choice.objects.create(question=question, order=position, text=text, is_correct=text == correct)
    return question


def question_data(choices, correct=(0,), *, question_type=QuestionType.SINGLE_CHOICE, existing=(), order=1, **extra):
    """POST data for the question form plus its choice formset."""
    total = max(4, len(choices))
    data = {
        'question_type': question_type,
        'order': order,
        'text': 'Which country uses this flag?',
        'explanation': 'Germany has three horizontal bands of black, red and gold.',
        'points': 1,
        'choices-TOTAL_FORMS': total,
        'choices-INITIAL_FORMS': len(existing),
        'choices-MIN_NUM_FORMS': 0,
        'choices-MAX_NUM_FORMS': 4,
    }
    for index, choice in enumerate(existing):
        data[f'choices-{index}-id'] = choice.pk
    for index, text in enumerate(choices):
        if text is None:
            data[f'choices-{index}-DELETE'] = 'on'
            data[f'choices-{index}-text'] = 'deleted'
            continue
        data[f'choices-{index}-text'] = text
        if index in correct:
            data[f'choices-{index}-is_correct'] = 'on'
    data.update(extra)
    return data


class QuizTestData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.creator = make_user('creator', CREATOR_GROUP)
        cls.other_creator = make_user('other', CREATOR_GROUP)
        cls.moderator = make_user('moderator', MODERATOR_GROUP)
        cls.learner = make_user('learner')

        europe = Continent.objects.get(code='EU')
        cls.germany = Country.objects.create(
            name='Germany', slug='germany', iso_alpha2='DE', iso_alpha3='DEU', continent=europe,
        )
        cls.flags = Category.objects.get(slug='flags')
        cls.architecture = Category.objects.get(slug='architecture')

        cls.published = make_quiz(cls.creator, 'Published Flags', status=PublicationStatus.PUBLISHED)
        cls.published.countries.add(cls.germany)
        cls.draft = make_quiz(cls.creator, 'Secret Draft Quiz')
        cls.pending = make_quiz(cls.creator, 'Pending Quiz', status=PublicationStatus.PENDING)
        cls.others_quiz = make_quiz(cls.other_creator, 'Other Creator Quiz')

    def login(self, user):
        self.client.force_login(user)

    def url(self, name, quiz, **kwargs):
        return reverse(f'quizzes:{name}', kwargs={'slug': quiz.slug, **kwargs})


class PublicQuizAccessTests(QuizTestData):
    def test_published_quiz_is_listed_and_viewable(self):
        response = self.client.get(reverse('quizzes:quiz-list'))
        self.assertEqual([quiz.title for quiz in response.context['quizzes']], ['Published Flags'])

        detail = self.client.get(self.published.get_absolute_url())
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.context['totals'], {'question_count': 1, 'max_points': 1})

    def test_detail_does_not_expose_answers_and_asks_visitors_to_log_in(self):
        response = self.client.get(self.published.get_absolute_url())

        self.assertNotContains(response, 'Belgium')
        self.assertNotContains(response, 'black, red and gold')
        self.assertContains(response, 'Log in to play')

        self.login(self.learner)
        self.assertContains(
            self.client.get(self.published.get_absolute_url()),
            reverse('progress:start', kwargs={'slug': self.published.slug}),
        )

    def test_unpublished_quizzes_are_hidden_from_visitors_and_other_users(self):
        for user in (None, self.learner, self.other_creator):
            if user:
                self.login(user)
            for quiz in (self.draft, self.pending):
                self.assertEqual(self.client.get(quiz.get_absolute_url()).status_code, 404, (user, quiz))

    def test_owner_and_moderator_can_see_unpublished_quiz(self):
        for user in (self.creator, self.moderator):
            self.login(user)
            self.assertEqual(self.client.get(self.draft.get_absolute_url()).status_code, 200)

    def test_preview_with_answers_is_limited_to_owner_and_moderators(self):
        url = self.url('quiz-preview', self.draft)
        self.assertRedirects(self.client.get(url), f"{reverse('accounts:login')}?next={url}")

        for user, status in ((self.learner, 404), (self.other_creator, 404), (self.creator, 200), (self.moderator, 200)):
            self.login(user)
            self.assertEqual(self.client.get(url).status_code, status, user)

        self.login(self.creator)
        self.assertContains(self.client.get(url), 'black, red and gold')


class QuizFilterTests(QuizTestData):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.houses = make_quiz(
            cls.other_creator, 'Dutch Houses', status=PublicationStatus.PUBLISHED, difficulty='advanced',
        )
        cls.houses.categories.set([cls.architecture])

    def titles(self, **params):
        response = self.client.get(reverse('quizzes:quiz-list'), params)
        return [quiz.title for quiz in response.context['quizzes']]

    def test_search_category_country_and_difficulty(self):
        self.assertEqual(self.titles(q='dutch'), ['Dutch Houses'])
        self.assertEqual(self.titles(category='architecture'), ['Dutch Houses'])
        self.assertEqual(self.titles(country='germany'), ['Published Flags'])
        self.assertEqual(self.titles(difficulty='advanced'), ['Dutch Houses'])

    def test_sort_by_title_and_ignore_invalid_values(self):
        self.assertEqual(self.titles(sort='title'), ['Dutch Houses', 'Published Flags'])
        self.assertEqual(self.titles(sort='-title'), ['Published Flags', 'Dutch Houses'])
        self.assertEqual(set(self.titles(category='nope', sort='DROP')), {'Dutch Houses', 'Published Flags'})

    def test_filters_never_reveal_unpublished_quizzes(self):
        self.assertEqual(self.titles(q='secret'), [])


class QuizCreatePermissionTests(QuizTestData):
    create_url = reverse('quizzes:quiz-create')

    def valid_data(self, **extra):
        return {
            'title': 'Brand New Quiz',
            'description': 'Twenty characters or more of description.',
            'difficulty': 'beginner',
            'categories': [self.flags.pk],
            'countries': [self.germany.pk],
            **extra,
        }

    def test_anonymous_users_are_sent_to_login(self):
        self.assertRedirects(self.client.get(self.create_url), f"{reverse('accounts:login')}?next={self.create_url}")

    def test_learners_and_moderators_cannot_create_quizzes(self):
        for user in (self.learner, self.moderator):
            self.login(user)
            self.assertEqual(self.client.post(self.create_url, self.valid_data()).status_code, 403)
        self.assertFalse(Quiz.objects.filter(title='Brand New Quiz').exists())

    def test_creator_creates_a_draft_owned_by_them(self):
        self.login(self.creator)
        response = self.client.post(
            self.create_url,
            self.valid_data(status='published', creator=self.other_creator.pk),
        )

        quiz = Quiz.objects.get(title='Brand New Quiz')
        self.assertRedirects(response, self.url_for_questions(quiz))
        self.assertEqual(quiz.creator, self.creator)
        self.assertEqual(quiz.status, PublicationStatus.DRAFT)
        self.assertEqual(quiz.slug, 'brand-new-quiz')

    def url_for_questions(self, quiz):
        return self.url('question-list', quiz)

    def test_validation_messages(self):
        self.login(self.creator)
        response = self.client.post(self.create_url, self.valid_data(title='Hey', description='short', categories=[]))

        form = response.context['form']
        self.assertIn('at least 5 characters', form.errors['title'][0])
        self.assertIn('at least 20 characters', form.errors['description'][0])
        self.assertEqual(form.errors['categories'], ['Choose at least one category.'])

    def test_cannot_link_another_creators_unpublished_guide(self):
        hidden_guide = Guide.objects.create(author=self.other_creator, title='Hidden guide', summary='s' * 20)
        own_guide = Guide.objects.create(author=self.creator, title='My guide', summary='s' * 20)
        self.login(self.creator)

        response = self.client.post(self.create_url, self.valid_data(guide=hidden_guide.pk))
        self.assertIn('guide', response.context['form'].errors)

        self.client.post(self.create_url, self.valid_data(guide=own_guide.pk))
        self.assertEqual(Quiz.objects.get(title='Brand New Quiz').guide, own_guide)


class QuizOwnershipTests(QuizTestData):
    def test_other_creators_get_404_on_every_management_url(self):
        self.login(self.other_creator)
        question = self.draft.questions.get()
        for name, kwargs in (
            ('quiz-update', {}),
            ('quiz-delete', {}),
            ('question-list', {}),
            ('question-create', {}),
            ('question-update', {'pk': question.pk}),
            ('question-delete', {'pk': question.pk}),
        ):
            url = self.url(name, self.draft, **kwargs)
            self.assertEqual(self.client.get(url).status_code, 404, name)
            if name != 'question-list':
                self.assertEqual(self.client.post(url, {'title': 'Hacked'}).status_code, 404, name)

        self.assertEqual(self.client.post(self.url('quiz-submit', self.draft)).status_code, 404)
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.title, 'Secret Draft Quiz')
        self.assertEqual(self.draft.status, PublicationStatus.DRAFT)
        self.assertTrue(Question.objects.filter(pk=question.pk).exists())

    def test_question_of_another_quiz_cannot_be_reached_through_own_quiz(self):
        self.login(self.creator)
        foreign_question = self.others_quiz.questions.get()
        for name in ('question-update', 'question-delete'):
            url = self.url(name, self.draft, pk=foreign_question.pk)
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(Question.objects.filter(pk=foreign_question.pk).exists())

    def test_owner_can_delete_question_and_quiz(self):
        self.login(self.creator)
        question = self.draft.questions.get()

        self.client.post(self.url('question-delete', self.draft, pk=question.pk))
        self.assertFalse(Question.objects.filter(pk=question.pk).exists())

        response = self.client.post(self.url('quiz-delete', self.draft))
        self.assertRedirects(response, reverse('learning:creator-dashboard'))
        self.assertFalse(Quiz.objects.filter(pk=self.draft.pk).exists())

    def test_played_quiz_cannot_be_deleted(self):
        QuizAttempt.objects.create(user=self.learner, quiz=self.published)
        self.login(self.creator)

        response = self.client.post(self.url('quiz-delete', self.published), follow=True)

        self.assertTrue(Quiz.objects.filter(pk=self.published.pk).exists())
        self.assertContains(response, 'cannot be deleted')


class ChoiceValidationTests(QuizTestData):
    def post_question(self, data, quiz=None):
        self.login(self.creator)
        return self.client.post(self.url('question-create', quiz or self.draft), data)

    def assert_rejected(self, data, message):
        before = (Question.objects.count(), Choice.objects.count())
        response = self.post_question(data)
        self.assertEqual(response.status_code, 200)
        self.assertIn(message, ' '.join(response.context['formset'].non_form_errors()))
        self.assertEqual((Question.objects.count(), Choice.objects.count()), before)

    def test_valid_question_is_saved_with_numbered_choices(self):
        response = self.post_question(question_data(['Germany', 'Belgium', 'Austria'], order=2))

        self.assertRedirects(response, self.url('question-list', self.draft))
        question = self.draft.questions.get(order=2)
        self.assertEqual(
            list(question.choices.values_list('order', 'text', 'is_correct')),
            [(1, 'Germany', True), (2, 'Belgium', False), (3, 'Austria', False)],
        )

    def test_multiple_correct_answers_are_rejected(self):
        self.assert_rejected(question_data(['Germany', 'Belgium'], correct=(0, 1), order=2), 'exactly one')

    def test_no_correct_answer_is_rejected(self):
        self.assert_rejected(question_data(['Germany', 'Belgium'], correct=(), order=2), 'exactly one')

    def test_duplicate_answers_are_rejected_case_insensitively(self):
        self.assert_rejected(question_data(['Germany', ' germany '], order=2), 'different')

    def test_too_few_choices_are_rejected(self):
        self.assert_rejected(question_data(['Germany'], order=2), 'between 2 and 4')

    def test_true_false_needs_exactly_two_choices(self):
        data = question_data(['True', 'False', 'Maybe'], question_type=QuestionType.TRUE_FALSE, order=2)
        self.assert_rejected(data, 'exactly 2')

        response = self.post_question(question_data(['True', 'False'], question_type=QuestionType.TRUE_FALSE, order=2))
        self.assertEqual(response.status_code, 302)

    def test_empty_choice_marked_correct_is_rejected(self):
        before = Question.objects.count()
        data = question_data(['Germany', 'Belgium'], correct=(0,), order=2)
        data['choices-2-is_correct'] = 'on'  # third row: ticked but no text
        response = self.post_question(data)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['formset'].forms[2].errors)
        self.assertEqual(Question.objects.count(), before)

    def test_invalid_points_and_duplicate_order_are_rejected(self):
        response = self.post_question(question_data(['Germany', 'Belgium'], order=1, points=0))

        errors = response.context['form'].errors
        self.assertIn('order', errors)
        self.assertIn('points', errors)

    def test_editing_can_move_the_correct_answer_and_delete_a_choice(self):
        question = self.draft.questions.get()
        germany, belgium, austria = question.choices.all()
        self.login(self.creator)

        data = question_data(['Germany', 'Belgium', None], correct=(1,), existing=[germany, belgium, austria])
        response = self.client.post(self.url('question-update', self.draft, pk=question.pk), data)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            list(question.choices.values_list('text', 'is_correct')),
            [('Germany', False), ('Belgium', True)],
        )

    def test_choice_from_another_question_cannot_be_taken_over(self):
        question = self.draft.questions.get()
        foreign = self.others_quiz.questions.get().choices.first()
        own = list(question.choices.all())
        self.login(self.creator)

        data = question_data(['Hijacked', 'Belgium', 'Austria'], existing=[foreign, own[1], own[2]])
        response = self.client.post(self.url('question-update', self.draft, pk=question.pk), data)

        self.assertEqual(response.status_code, 200)
        foreign.refresh_from_db()
        self.assertEqual(foreign.text, 'Germany')
        self.assertEqual(foreign.question.quiz, self.others_quiz)


TEMP_MEDIA = tempfile.mkdtemp()


def image_upload(name='flag.png', image_format='PNG'):
    buffer = BytesIO()
    Image.new('RGB', (8, 8), '#000000').save(buffer, format=image_format)
    return SimpleUploadedFile(name, buffer.getvalue())


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class QuestionImageTests(QuizTestData):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def post_with_image(self, upload, **extra):
        self.login(self.creator)
        data = question_data(['Germany', 'Belgium'], order=2, image=upload, **extra)
        return self.client.post(self.url('question-create', self.draft), data)

    def test_image_needs_alt_text_and_credit(self):
        errors = self.post_with_image(image_upload()).context['form'].errors
        self.assertIn('image_alt', errors)
        self.assertIn('image_credit', errors)

    def test_unsupported_image_type_is_rejected(self):
        response = self.post_with_image(image_upload('flag.gif', 'GIF'), image_alt='A flag', image_credit='Own work')
        self.assertIn('image', response.context['form'].errors)

    def test_valid_image_question_is_saved(self):
        response = self.post_with_image(image_upload(), image_alt='A black, red and gold flag', image_credit='Own work')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.draft.questions.get(order=2).image.name.startswith('quizzes/questions/'))


class PublicationTests(QuizTestData):
    def submit(self, quiz):
        self.login(self.creator)
        self.client.post(self.url('quiz-submit', quiz))
        quiz.refresh_from_db()
        return quiz

    def test_valid_draft_can_be_submitted(self):
        self.assertEqual(self.submit(self.draft).status, PublicationStatus.PENDING)

    def test_quiz_without_questions_cannot_be_submitted(self):
        empty = make_quiz(self.creator, 'Empty Quiz', questions=0)
        self.assertEqual(self.submit(empty).status, PublicationStatus.DRAFT)

    def test_quiz_with_invalid_stored_choices_cannot_be_submitted(self):
        broken = make_quiz(self.creator, 'Broken Quiz', questions=0)
        add_question(broken, 1, correct='Nowhere')  # no correct choice
        self.assertEqual(self.submit(broken).status, PublicationStatus.DRAFT)

    def test_invalid_pending_quiz_cannot_be_approved(self):
        Choice.objects.filter(question__quiz=self.pending).update(is_correct=False)
        with self.assertRaises(ValidationError):
            review_quiz(self.pending, self.moderator, approve=True)
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.status, PublicationStatus.PENDING)

    def test_moderator_approves_pending_quiz(self):
        self.login(self.moderator)
        response = self.client.post(self.url('quiz-review', self.pending), {'decision': 'approve'})

        self.assertRedirects(response, reverse('learning:review-list'))
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.status, PublicationStatus.PUBLISHED)
        self.assertIsNotNone(self.pending.published_at)

    def test_moderator_rejects_with_note_and_creator_can_resubmit(self):
        self.login(self.moderator)
        self.client.post(self.url('quiz-review', self.pending), {'decision': 'reject', 'moderation_note': 'Fix Q1'})
        self.pending.refresh_from_db()
        self.assertEqual((self.pending.status, self.pending.moderation_note), (PublicationStatus.REJECTED, 'Fix Q1'))

        self.assertEqual(self.submit(self.pending).status, PublicationStatus.PENDING)

    def test_creators_and_learners_cannot_review(self):
        for user in (self.creator, self.learner):
            self.login(user)
            response = self.client.post(self.url('quiz-review', self.pending), {'decision': 'approve'})
            self.assertEqual(response.status_code, 403)
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.status, PublicationStatus.PENDING)

    def test_moderator_cannot_approve_own_or_draft_quiz(self):
        own = make_quiz(self.moderator, 'Moderator Quiz', status=PublicationStatus.PENDING)
        with self.assertRaises(PermissionDenied):
            review_quiz(own, self.moderator, approve=True)
        with self.assertRaises(ValidationError):
            review_quiz(self.draft, self.moderator, approve=True)

    def test_status_cannot_be_set_through_the_edit_form(self):
        self.login(self.creator)
        self.client.post(self.url('quiz-update', self.draft), {
            'title': 'Secret Draft Quiz',
            'description': 'A short description of this quiz.',
            'difficulty': 'beginner',
            'categories': [self.flags.pk],
            'status': 'published',
        })
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, PublicationStatus.DRAFT)

    def test_editing_a_published_quiz_or_its_questions_returns_it_to_draft(self):
        self.login(self.creator)
        question = self.published.questions.get()
        choices = list(question.choices.all())
        data = question_data(['Germany', 'Belgium', 'Austria'], existing=choices)

        response = self.client.post(self.url('question-update', self.published, pk=question.pk), data, follow=True)

        self.published.refresh_from_db()
        self.assertEqual(self.published.status, PublicationStatus.DRAFT)
        self.assertContains(response, 'moved back to Draft')
        self.assertEqual(self.client.get(self.published.get_absolute_url()).status_code, 200)  # owner still sees it
        self.client.logout()
        self.assertEqual(self.client.get(self.published.get_absolute_url()).status_code, 404)


class CreatorDashboardTests(QuizTestData):
    def test_dashboard_lists_own_quizzes_and_filters_by_status(self):
        self.login(self.creator)
        url = reverse('learning:creator-dashboard')

        quizzes = self.client.get(url).context['quizzes']
        self.assertEqual({quiz.title for quiz in quizzes}, {'Published Flags', 'Secret Draft Quiz', 'Pending Quiz'})

        pending = self.client.get(url, {'status': 'pending'}).context['quizzes']
        self.assertEqual([quiz.title for quiz in pending], ['Pending Quiz'])

    def test_moderation_queue_lists_pending_quizzes(self):
        self.login(self.moderator)
        response = self.client.get(reverse('learning:review-list'))

        self.assertEqual(list(response.context['pending_quizzes']), [self.pending])
