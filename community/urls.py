from django.urls import path

from . import views

app_name = 'community'

urlpatterns = [
    path('creator/apply/', views.CreatorApplicationCreateView.as_view(), name='apply'),
    path('creator/applications/', views.MyApplicationsView.as_view(), name='my-applications'),
    path('moderation/applications/', views.ApplicationReviewListView.as_view(), name='review-list'),
    path(
        'moderation/applications/<int:pk>/',
        views.ApplicationReviewView.as_view(),
        name='review-detail',
    ),
]
