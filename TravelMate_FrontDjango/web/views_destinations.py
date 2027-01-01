"""US07 : créer et gérer des destinations (Personne B). Réservé aux administrateurs."""
from functools import wraps

from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .views import api, call, connected
from .views_trips import error_lines
from .views_reviews import load_reviews

# Mêmes tags que dans le seed et le front React
TAGS = ["Ville", "Gastronomie", "Culture", "Photographie", "Plage", "Nature", "Aventure"]


def admin_only(view):
    """Laisse passer uniquement un compte administrateur (rôle lu via /auth/me/)."""
    @wraps(view)
    def wrapper(request, *args, **kw):
        ok, me = api(request, "get", "/auth/me/")
        if not ok or me.get("role") != "admin":
            messages.error(request, "Accès réservé aux administrateurs.")
            return redirect("feed")
        return view(request, *args, **kw)
    return wrapper


def read_form(post):
    body = {
        "name": (post.get("name") or "").strip(),
        "country": (post.get("country") or "").strip(),
        "description": (post.get("description") or "").strip(),
        "best_season": (post.get("best_season") or "").strip(),
        "avg_budget": post.get("avg_budget") or 0,
        "tags": post.getlist("tags"),
    }
    cover = (post.get("cover") or "").strip()
    if cover:  # on n'écrase pas une couverture existante avec une valeur vide
        body["cover"] = cover
    return body


def send_image(request, slug):
    """L'image part dans une seconde requête (multipart), après les champs texte."""
    image = request.FILES.get("image")
    if not image:
        return True
    ok, data = api(request, "put", f"/destinations/{slug}/",
                   files={"image": (image.name, image, image.content_type)})
    if not ok:
        for line in error_lines(data):
            messages.error(request, line)
    return ok


def form_page(request, dest, title):
    return render(request, "destinations_admin/form.html", {
        "d": dest, "title": title, "all_tags": TAGS,
        "selected": dest.get("tags") or [],
    })


@connected
@admin_only
def dest_manage(request):
    items = call(request, "get", "/destinations/?limit=100", [])
    return render(request, "destinations_admin/list.html", {"destinations": items or []})


@connected
@admin_only
def dest_new(request):
    if request.method == "POST":
        body = read_form(request.POST)
        ok, data = api(request, "post", "/destinations/", json=body)
        if ok:
            send_image(request, data["slug"])
            messages.success(request, "Destination créée.")
            return redirect("dest_manage")
        for line in error_lines(data):
            messages.error(request, line)
        return form_page(request, body, "Nouvelle destination")
    return form_page(request, {}, "Nouvelle destination")


@connected
@admin_only
def dest_edit(request, slug):
    if request.method == "POST":
        body = read_form(request.POST)
        ok, data = api(request, "put", f"/destinations/{slug}/", json=body)
        if ok:
            send_image(request, slug)
            messages.success(request, "Destination modifiée.")
            return redirect("dest_manage")
        for line in error_lines(data):
            messages.error(request, line)
        body["slug"] = slug
        return form_page(request, body, "Modifier la destination")
    ok, dest = api(request, "get", f"/destinations/{slug}/")
    if not ok:
        raise Http404("Destination introuvable")
    return form_page(request, dest, "Modifier la destination")


@require_POST
@connected
@admin_only
def dest_delete(request, slug):
    if call(request, "delete", f"/destinations/{slug}/") is not None:
        messages.success(request, "Destination supprimée.")
    return redirect("dest_manage")


# ---------------------------------------------------------------------------
# US08 : consulter les destinations disponibles (tous les utilisateurs connectés)
# ---------------------------------------------------------------------------

@connected
def dest_list(request):
    filters = {k: request.GET.get(k, "").strip() for k in ("q", "tag", "ordering")}
    params = {k: v for k, v in filters.items() if v}
    items = call(request, "get", "/destinations/", [], params=params)
    return render(request, "destinations/list.html", {
        "destinations": items or [], "all_tags": TAGS, **filters,
    })


@connected
def dest_detail(request, slug):
    ok, dest = api(request, "get", f"/destinations/{slug}/")
    if not ok:
        raise Http404("Destination introuvable")
    posts = call(request, "get", f"/destinations/{slug}/posts/", [], params={"limit": 20})
    return render(request, "destinations/detail.html", {
        "d": dest, "posts": posts or [],
        "rv": load_reviews(request, "place", slug)})