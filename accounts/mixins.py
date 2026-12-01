from django.conf import settings
from django.shortcuts import redirect


class AnonymousRequiredMixin:
    """Send already-authenticated users away from pages such as registration."""

    authenticated_redirect_url = settings.LOGIN_REDIRECT_URL

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.authenticated_redirect_url)
        return super().dispatch(request, *args, **kwargs)
