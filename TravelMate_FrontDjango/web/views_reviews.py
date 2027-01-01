"""US22 : avis sur un prestataire, un voyage ou un lieu (Personne B)."""
from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .views import api, connected
from .views_trips import error_lines

TARGETS = {"provider": "Prestataire", "trip": "Voyage", "place": "Lieu"}
ABOUT = {"provider": "Sur ton profil", "trip": "Sur ton voyage", "place": "Sur un lieu"}


def stars(n):
    n = max(0, min(5, int(round(n or 0))))
    return "★" * n + "☆" * (5 - n)


def load_reviews(request, target_type, target_id, next_url=None):
    """Prépare tout ce que le bloc d'avis (_block.html) doit afficher."""
    ok, data = api(request, "get", "/reviews/",
                   params={"target_type": target_type, "target_id": target_id})
    _, me = api(request, "get", "/auth/me/")
    my_id = (me or {}).get("id")
    results = data.get("results", []) if ok and isinstance(data, dict) else []
    for r in results:
        r["stars"] = stars(r["rating"])
        r["is_mine"] = r.get("author_id") == my_id
    mine = next((r for r in results if r["is_mine"]), None)
    average = data.get("average", 0) if ok and isinstance(data, dict) else 0
    return {
        "target_type": target_type, "target_id": target_id,
        "count": len(results), "average": average, "average_stars": stars(average),
        "results": results, "mine": mine,
        "next": next_url or request.get_full_path(),
    }


def check_type(target_type):
    if target_type not in TARGETS:
        ABOUT = {"provider": "Sur ton profil", "trip": "Sur ton voyage", "place": "Sur un lieu"}
        raise Http404("Type d'avis inconnu")


def safe_next(request, fallback):
    url = request.POST.get("next", "")
    return url if url_has_allowed_host_and_scheme(url, {request.get_host()}) else fallback


@connected
def reviews_page(request, target_type, target_id):
    """Page générique : sert surtout aux avis sur un voyage."""
    check_type(target_type)
    return render(request, "reviews/page.html", {
        "title": request.GET.get("title") or TARGETS[target_type],
        "kind": TARGETS[target_type],
        "rv": load_reviews(request, target_type, target_id),
    })


@require_POST
@connected
def review_save(request, target_type, target_id):
    """Crée l'avis, ou le modifie si review_id est fourni."""
    check_type(target_type)
    back_url = safe_next(request, "feed")
    try:
        rating = int(request.POST.get("rating", ""))
    except ValueError:
        rating = 0
    if not 1 <= rating <= 5:
        messages.error(request, "Choisis une note entre 1 et 5.")
        return redirect(back_url)
    comment = (request.POST.get("comment") or "").strip()
    review_id = request.POST.get("review_id")
    if review_id:
        ok, data = api(request, "put", f"/reviews/{review_id}/",
                       json={"rating": rating, "comment": comment})
        done = "Avis modifié."
    else:
        ok, data = api(request, "post", "/reviews/", json={
            "target_type": target_type, "target_id": target_id,
            "rating": rating, "comment": comment})
        done = "Merci pour ton avis !"
    if ok:
        messages.success(request, done)
    else:
        for line in error_lines(data):
            messages.error(request, line)
    return redirect(back_url)


@require_POST
@connected
def review_delete(request, rid):
    ok, data = api(request, "delete", f"/reviews/{rid}/")
    if ok:
        messages.success(request, "Avis supprimé.")
    else:
        for line in error_lines(data):
            messages.error(request, line)
    return redirect(safe_next(request, "feed"))


@connected
def reviews_received(request):
    """Avis reçus (sur moi et sur mes voyages)."""
    ok, data = api(request, "get", "/reviews/received/")
    results, average = [], 0
    if ok and isinstance(data, dict):
        results, average = data.get("results", []), data.get("average", 0)
        for r in results:
            r["stars"] = stars(r["rating"])
            r["kind"] = ABOUT.get(r["target_type"], r["target_type"])
    else:
        for line in error_lines(data):
            messages.error(request, line)
    return render(request, "reviews/received.html", {
        "results": results, "count": len(results),
        "average": average, "average_stars": stars(average),
    })