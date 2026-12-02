from django.views.generic import TemplateView

from learning.models import Category
from learning.services import published_guides


class HomeView(TemplateView):
    template_name = 'core/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['latest_guides'] = (
            published_guides()
            .select_related('author')
            .prefetch_related('categories', 'countries')[:3]
        )
        context['categories'] = Category.objects.all()
        return context
