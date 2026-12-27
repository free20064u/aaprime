from django.core.paginator import Paginator


PAGE_SIZE = 10


def paginate(request, queryset, *, per_page=PAGE_SIZE):
    """Return the requested page, showing ten records by default."""
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))