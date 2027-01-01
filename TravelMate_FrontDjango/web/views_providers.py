from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect, render

from .views import api, connected
from .views_trips import error_lines
from .views_reviews import load_reviews

SERVICE_TYPES = [("guide", "Guide"), ("chauffeur", "Chauffeur")]
ORDERINGS = [("newest", "Plus récents"), ("rate_asc", "Tarif croissant"), ("rate_desc", "Tarif décroissant")]
FILTERS = ("q", "service_type", "city", "country", "min_rate", "max_rate",
           "available_from", "available_to", "ordering")
PAGE = 12


def traveler_only(view):
    """Réservé aux voyageurs : le rôle est vérifié auprès du back (/auth/me/)."""
    @wraps(view)
    def wrapper(request, *args, **kw):
        ok, me = api(request, "get", "/auth/me/")
        if not ok or me.get("role") != "traveler":
            messages.error(request, "Cette page est réservée aux voyageurs.")
            return redirect("feed")
        return view(request, *args, **kw)
    return wrapper



@connected
@traveler_only
def provider_list(request):
    params = {k: request.GET.get(k, "").strip() for k in FILTERS}
    params = {k: v for k, v in params.items() if v}
    try:
        page = max(int(request.GET.get("page", 1)), 1)
    except ValueError:
        page = 1

    # on demande une fiche de plus que la page pour savoir s'il y a une page suivante
    ok, data = api(request, "get", "/providers/",
                   params={**params, "limit": PAGE + 1, "skip": (page - 1) * PAGE})
    providers = []
    if ok:
        providers = data
    else:
        for line in error_lines(data):
            messages.error(request, line)
    has_next = len(providers) > PAGE
    providers = providers[:PAGE]

    keep = request.GET.copy()
    keep.pop("page", None)
    return render(request, "providers/list.html", {
        "providers": providers, "f": params, "service_types": SERVICE_TYPES,
        "orderings": ORDERINGS, "page": page, "has_next": has_next,
        "has_prev": page > 1, "query": keep.urlencode(),
        "filtered": bool(params),
    })


@connected
@traveler_only
def provider_detail(request, uid):
    ok, data = api(request, "get", f"/providers/{uid}/")
    if not ok:
        for line in error_lines(data):
            messages.error(request, line)
        return redirect("provider_list")
    return render(request, "providers/detail.html", {
        "p": data, "rv": load_reviews(request, "provider", uid)})