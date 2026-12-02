from django.contrib.auth.mixins import PermissionRequiredMixin
from django.shortcuts import get_object_or_404
from django.utils.functional import cached_property

from .models import Guide


class OwnGuidesMixin(PermissionRequiredMixin):
    """Creator views over the current user's own guides.

    Other creators' guides are excluded from the queryset, so changing the slug
    in the URL returns 404 instead of exposing or modifying their content.
    """

    def get_queryset(self):
        return Guide.objects.filter(author=self.request.user)


class OwnGuideSectionMixin(PermissionRequiredMixin):
    """Section views nested under /creator/guides/<slug>/sections/.

    The parent guide must belong to the current user, and sections are looked
    up only inside that guide, so a section id from another guide returns 404.
    """

    @cached_property
    def guide(self):
        return get_object_or_404(Guide, slug=self.kwargs['slug'], author=self.request.user)

    def get_queryset(self):
        return self.guide.sections.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['guide'] = self.guide
        return context
