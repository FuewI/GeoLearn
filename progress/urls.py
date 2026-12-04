from django.urls import path

from . import views

app_name = 'progress'

urlpatterns = [
    path('quizzes/<slug:slug>/start/', views.StartQuizView.as_view(), name='start'),
    path('play/<int:pk>/', views.PlayView.as_view(), name='play'),
    path('play/<int:pk>/answers/<int:answer_pk>/', views.AnswerFeedbackView.as_view(), name='feedback'),
    path('attempts/<int:pk>/results/', views.ResultsView.as_view(), name='results'),
    path('progress/', views.LearningDashboardView.as_view(), name='dashboard'),
    path('progress/history/', views.QuizHistoryView.as_view(), name='history'),
    path('leaderboard/', views.LeaderboardView.as_view(), name='leaderboard'),
]
