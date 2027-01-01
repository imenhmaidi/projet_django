"""US14 : organiser un itinéraire détaillé pour un voyage (Personne B)."""
from datetime import date, timedelta

from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .views import api, connected
from .views_trips import error_lines

CATEGORIES = [
    ("sight", "🏛 Visite"), ("food", "🍽 Restaurant"), ("nature", "🌿 Nature"),
    ("stay", "🛏 Hébergement"), ("transport", "🚆 Transport"), ("other", "📍 Autre"),
]
STATUSES = [("todo", "À faire"), ("booked", "Réservé"), ("done", "Fait")]
CATEGORY_LABEL = dict(CATEGORIES)
STOP_KEYS = ("title", "category", "time", "duration_min", "lat", "lng", "cost", "status", "notes")
MAX_DAYS = 30


# ---------- Aides ----------

def fetch(request, tid):
    """Renvoie (voyage, itinéraire ou None). 404 si le voyage n'est pas à toi."""
    ok, trip = api(request, "get", f"/trips/{tid}/")
    if not ok:
        raise Http404("Voyage introuvable")
    ok, it = api(request, "get", f"/itineraries/by-trip/{tid}/")
    if not ok:
        raise Http404("Itinéraire introuvable")
    return trip, (it if it.get("id") else None)  # l'API renvoie 204 (vide) s'il n'y en a pas


def clean_days(it):
    """Jours et étapes au format attendu par l'API (sans les identifiants)."""
    return [
        {"title": d["title"], "stops": [{k: s.get(k) for k in STOP_KEYS} for s in d["stops"]]}
        for d in it["days"]
    ]


def mutate(request, tid, change):
    """Lit l'itinéraire, applique `change(days)`, puis le renvoie à l'API (PUT)."""
    trip, it = fetch(request, tid)
    if not it:
        raise Http404("Itinéraire introuvable")
    days = clean_days(it)
    try:
        change(days)
    except IndexError:
        raise Http404("Jour ou étape introuvable")
    except ValueError as e:
        messages.error(request, str(e))
        return redirect("itinerary", tid=tid)
    body = {"title": it["title"], "destination": it["destination"],
            "description": it.get("description", ""), "is_public": it["is_public"], "days": days}
    ok, data = api(request, "put", f"/itineraries/{it['id']}/", json=body)
    if not ok:
        for line in error_lines(data):
            messages.error(request, line)
    return redirect("itinerary", tid=tid)


def read_stop(post):
    title = (post.get("title") or "").strip()
    if not title:
        raise ValueError("Le titre de l'étape est obligatoire.")

    def number(name, cast, label):
        raw = (post.get(name) or "").strip().replace(",", ".")
        if not raw:
            return None
        try:
            return cast(raw)
        except ValueError:
            raise ValueError(f"{label} invalide.")

    return {
        "title": title,
        "category": post.get("category") or "other",
        "time": (post.get("time") or "").strip(),
        "duration_min": number("duration_min", int, "Durée"),
        "lat": None, "lng": None,
        "cost": number("cost", float, "Coût") or 0,
        "status": post.get("status") or "todo",
        "notes": (post.get("notes") or "").strip(),
    }


# ---------- Vues ----------

@connected
def itinerary(request, tid):
    trip, it = fetch(request, tid)
    ctx = {"trip": trip, "it": it, "categories": CATEGORIES, "statuses": STATUSES}
    if it:
        start = date.fromisoformat(trip["start_date"])
        for i, d in enumerate(it["days"]):
            d["idx"] = i
            d["date"] = start + timedelta(days=i)
            for j, s in enumerate(d["stops"]):
                s["idx"] = j
                s["category_label"] = CATEGORY_LABEL.get(s["category"], s["category"])
        ctx["over_budget"] = bool(trip.get("budget")) and it["budget"] > trip["budget"]
    return render(request, "trips/itinerary.html", ctx)


@require_POST
@connected
def itinerary_create(request, tid):
    trip, it = fetch(request, tid)
    if it:
        return redirect("itinerary", tid=tid)
    start = date.fromisoformat(trip["start_date"])
    end = date.fromisoformat(trip["end_date"])
    count = max(1, min((end - start).days + 1, MAX_DAYS))
    if (end - start).days + 1 > MAX_DAYS:
        messages.info(request, f"L'itinéraire est limité à {MAX_DAYS} jours.")
    body = {
        "title": trip["title"], "destination": trip["destination"], "description": "",
        "is_public": False, "trip": tid,
        "days": [{"title": f"Jour {i + 1}", "stops": []} for i in range(count)],
    }
    ok, data = api(request, "post", "/itineraries/", json=body)
    if ok:
        messages.success(request, "Itinéraire créé : ajoute tes étapes jour par jour.")
    else:
        for line in error_lines(data):
            messages.error(request, line)
    return redirect("itinerary", tid=tid)


@require_POST
@connected
def itinerary_delete(request, tid):
    trip, it = fetch(request, tid)
    if it:
        ok, data = api(request, "delete", f"/itineraries/{it['id']}/")
        if ok:
            messages.success(request, "Itinéraire supprimé.")
        else:
            for line in error_lines(data):
                messages.error(request, line)
    return redirect("trips")


@require_POST
@connected
def day_add(request, tid):
    def change(days):
        title = (request.POST.get("title") or "").strip() or f"Jour {len(days) + 1}"
        days.append({"title": title, "stops": []})
    return mutate(request, tid, change)


@require_POST
@connected
def day_delete(request, tid, d):
    return mutate(request, tid, lambda days: days.pop(d))


@require_POST
@connected
def stop_add(request, tid, d):
    return mutate(request, tid, lambda days: days[d]["stops"].append(read_stop(request.POST)))


@require_POST
@connected
def stop_delete(request, tid, d, s):
    return mutate(request, tid, lambda days: days[d]["stops"].pop(s))


@require_POST
@connected
def stop_status(request, tid, d, s):
    def change(days):
        status = request.POST.get("status")
        if status not in dict(STATUSES):
            raise ValueError("Statut invalide.")
        days[d]["stops"][s]["status"] = status
    return mutate(request, tid, change)


@require_POST
@connected
def stop_move(request, tid, d, s, direction):
    def change(days):
        stops = days[d]["stops"]
        stops[s]  # lève IndexError si l'étape n'existe pas
        j = s - 1 if direction == "up" else s + 1
        if 0 <= j < len(stops):
            stops[s], stops[j] = stops[j], stops[s]
    return mutate(request, tid, change)