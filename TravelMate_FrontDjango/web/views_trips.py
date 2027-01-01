"""US05 : créer et gérer ses voyages (Personne B)."""
from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .views import api, call, connected

FIELDS = ("title", "destination", "start_date", "end_date", "budget", "description")
ACTIVITY_SUGGESTIONS = [
    ("🥾", "Randonnée"), ("🏖️", "Plage"), ("🏛️", "Visites culturelles"),
    ("🍜", "Gastronomie"), ("📸", "Photographie"), ("🛍️", "Shopping"),
    ("🎭", "Musées et spectacles"), ("🌃", "Vie nocturne"), ("🏄", "Sports nautiques"),
    ("🚗", "Road trip"), ("🧖", "Détente et spa"), ("🏘️", "Vie locale"),
]


def error_lines(data):
    """Transforme la réponse d'erreur de l'API en liste de phrases lisibles."""
    if isinstance(data, (list, tuple)):  # ex. ValidationError("message") côté DRF
        return [str(x) for x in data]
    if not isinstance(data, dict):
        return [str(data)]
    lines = []
    for key, val in data.items():
        if isinstance(val, (list, tuple)):
            val = " ".join(str(x) for x in val)
        lines.append(str(val) if key in ("error", "detail", "non_field_errors") else f"{key} : {val}")
    return lines


def read_form(post):
    """Construit le corps JSON attendu par l'API à partir du formulaire."""
    body = {f: (post.get(f) or "").strip() for f in FIELDS}
    try:
        body["budget"] = float(body["budget"].replace(",", ".") or 0)
    except ValueError:
        body["budget"] = -1  # l'API refusera et affichera l'erreur
        # cases cochées + activités personnalisées (une par ligne), sans doublon
    chosen = post.getlist("activities")
    chosen += [a.strip() for a in (post.get("other_activities") or "").splitlines()]
    body["activities"] = list(dict.fromkeys(a.strip() for a in chosen if a.strip()))
    return body


def destinations(request):
    items = call(request, "get", "/destinations/", [])
    if isinstance(items, dict):  # réponse paginée éventuelle
        items = items.get("results", [])
    return items or []


def form_context(request, trip, title):
    chosen = trip.get("activities") or []
    labels = [label for _, label in ACTIVITY_SUGGESTIONS]
    return {
        "trip": trip, "title": title, "destinations": destinations(request),
        "suggestions": ACTIVITY_SUGGESTIONS,
        "extra_activities": "\n".join(a for a in chosen if a not in labels),
    }


@connected
def trip_list(request):
    trips = call(request, "get", "/trips/", [])
    if isinstance(trips, dict):
        trips = trips.get("results", [])
    return render(request, "trips/list.html", {"trips": trips or []})


@connected
def trip_new(request):
    if request.method == "POST":
        body = read_form(request.POST)
        ok, data = api(request, "post", "/trips/", json=body)
        if ok:
            messages.success(request, "Voyage créé.")
            return redirect("trips")
        for line in error_lines(data):
            messages.error(request, line)
        body["activities_text"] = request.POST.get("activities", "")
        return render(request, "trips/form.html", form_context(request, body, "Nouveau voyage"))
    prefill = {"destination": request.GET.get("destination", "")}  # depuis la page d'une destination
    return render(request, "trips/form.html", form_context(request, prefill, "Nouveau voyage"))


@connected
def trip_edit(request, tid):
    if request.method == "POST":
        body = read_form(request.POST)
        ok, data = api(request, "put", f"/trips/{tid}/", json=body)
        if ok:
            messages.success(request, "Voyage modifié.")
            return redirect("trips")
        for line in error_lines(data):
            messages.error(request, line)
        body["id"] = tid
        body["activities_text"] = request.POST.get("activities", "")
        return render(request, "trips/form.html", form_context(request, body, "Modifier le voyage"))
    ok, trip = api(request, "get", f"/trips/{tid}/")
    if not ok:
        raise Http404("Voyage introuvable")
    trip["activities_text"] = "\n".join(trip.get("activities") or [])
    return render(request, "trips/form.html", form_context(request, trip, "Modifier le voyage"))


@require_POST
@connected
def trip_delete(request, tid):
    if call(request, "delete", f"/trips/{tid}/") is not None:
        messages.success(request, "Voyage supprimé.")
    return redirect("trips")


@connected
def trip_explore(request):
    """US06 : consulter les voyages des autres voyageurs."""
    q = request.GET.get("q", "").strip()
    trips = call(request, "get", "/trips/explore/", [], params={"q": q} if q else {})
    if isinstance(trips, dict):
        trips = trips.get("results", [])
    return render(request, "trips/explore.html", {"trips": trips or [], "q": q})