from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, RedirectView, UpdateView

from .forms import ProfileForm, RegistrationForm
from .mixins import AnonymousRequiredMixin

User = get_user_model()


class RegisterView(AnonymousRequiredMixin, CreateView):
    form_class = RegistrationForm
    template_name = 'accounts/register.html'
    success_url = reverse_lazy('core:home')

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, f'Welcome to GeoLearn, {self.object.username}!')
        return response


class UserLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, f'Welcome back, {form.get_user().username}!')
        return super().form_valid(form)


class UserLogoutView(LogoutView):
    """Django's LogoutView only accepts POST, which protects against CSRF logout links."""

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.info(request, 'You have been logged out.')
        return response


class ProfileDetailView(DetailView):
    model = User
    slug_field = 'username'
    slug_url_kwarg = 'username'
    context_object_name = 'profile_user'
    template_name = 'accounts/profile_detail.html'

    def get_queryset(self):
        return User.objects.filter(is_active=True).select_related('home_country')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_owner'] = self.request.user.pk == self.object.pk
        return context


class MyProfileView(LoginRequiredMixin, RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        return reverse('accounts:profile-detail', kwargs={'username': self.request.user.username})


class ProfileEditView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    form_class = ProfileForm
    template_name = 'accounts/profile_edit.html'
    success_message = 'Your profile has been updated.'

    def get_object(self, queryset=None):
        # Always the logged-in user: there is no id in the URL to tamper with.
        # A fresh instance keeps request.user untouched if the form is invalid.
        return User.objects.get(pk=self.request.user.pk)

    def get_success_url(self):
        return reverse('accounts:profile-detail', kwargs={'username': self.object.username})
