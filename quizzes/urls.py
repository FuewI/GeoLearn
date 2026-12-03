from django.urls import path

from . import views

app_name = 'quizzes'

urlpatterns = [
    # Public
    path('quizzes/', views.QuizListView.as_view(), name='quiz-list'),
    path('quizzes/<slug:slug>/', views.QuizDetailView.as_view(), name='quiz-detail'),

    # Creator area
    path('creator/quizzes/new/', views.QuizCreateView.as_view(), name='quiz-create'),
    path('creator/quizzes/<slug:slug>/edit/', views.QuizUpdateView.as_view(), name='quiz-update'),
    path('creator/quizzes/<slug:slug>/delete/', views.QuizDeleteView.as_view(), name='quiz-delete'),
    path('creator/quizzes/<slug:slug>/submit/', views.QuizSubmitView.as_view(), name='quiz-submit'),
    path('creator/quizzes/<slug:slug>/preview/', views.QuizPreviewView.as_view(), name='quiz-preview'),
    path('creator/quizzes/<slug:slug>/questions/', views.QuestionListView.as_view(), name='question-list'),
    path('creator/quizzes/<slug:slug>/questions/new/', views.QuestionCreateView.as_view(), name='question-create'),
    path(
        'creator/quizzes/<slug:slug>/questions/<int:pk>/edit/',
        views.QuestionUpdateView.as_view(),
        name='question-update',
    ),
    path(
        'creator/quizzes/<slug:slug>/questions/<int:pk>/delete/',
        views.QuestionDeleteView.as_view(),
        name='question-delete',
    ),

    # Moderation
    path('moderation/quizzes/<slug:slug>/review/', views.QuizReviewView.as_view(), name='quiz-review'),
]
