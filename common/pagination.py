from django.core.paginator import Paginator


PAGE_SIZE = 10


def paginate(request, queryset, *, per_page=PAGE_SIZE):
    """Return the requested page, showing ten records by default."""
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


def pagination_query(request):
    """Return URL-encoded query parameters excluding page and blank values."""
    params = request.GET.copy()
    params.pop("page", None)
    for key in list(params.keys()):
        if not any(params.getlist(key)):
            params.pop(key)
    return params.urlencode()