from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.UserLoginView.as_view(), name='login'),
    path('logout/', views.UserLogoutView.as_view(), name='logout'),
    path('profile/', views.MyProfileView.as_view(), name='my-profile'),
    path('profile/edit/', views.ProfileEditView.as_view(), name='profile-edit'),
    path('users/<str:username>/', views.ProfileDetailView.as_view(), name='profile-detail'),
]
