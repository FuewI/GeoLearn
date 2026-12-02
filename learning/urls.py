from django.urls import path

from . import views

app_name = 'learning'

urlpatterns = [
    # Public
    path('categories/', views.CategoryListView.as_view(), name='category-list'),
    path('categories/<slug:slug>/', views.CategoryDetailView.as_view(), name='category-detail'),
    path('guides/', views.GuideListView.as_view(), name='guide-list'),
    path('guides/<slug:slug>/', views.GuideDetailView.as_view(), name='guide-detail'),

    # Creator area
    path('creator/', views.CreatorDashboardView.as_view(), name='creator-dashboard'),
    path('creator/guides/new/', views.GuideCreateView.as_view(), name='guide-create'),
    path('creator/guides/<slug:slug>/edit/', views.GuideUpdateView.as_view(), name='guide-update'),
    path('creator/guides/<slug:slug>/delete/', views.GuideDeleteView.as_view(), name='guide-delete'),
    path('creator/guides/<slug:slug>/submit/', views.GuideSubmitView.as_view(), name='guide-submit'),
    path('creator/guides/<slug:slug>/sections/', views.SectionListView.as_view(), name='section-list'),
    path('creator/guides/<slug:slug>/sections/new/', views.SectionCreateView.as_view(), name='section-create'),
    path(
        'creator/guides/<slug:slug>/sections/<int:pk>/edit/',
        views.SectionUpdateView.as_view(),
        name='section-update',
    ),
    path(
        'creator/guides/<slug:slug>/sections/<int:pk>/delete/',
        views.SectionDeleteView.as_view(),
        name='section-delete',
    ),

    # Moderation
    path('moderation/guides/', views.GuideReviewListView.as_view(), name='review-list'),
    path('moderation/guides/<slug:slug>/review/', views.GuideReviewView.as_view(), name='guide-review'),
]
