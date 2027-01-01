"""US17 : demander une réservation à un guide / chauffeur (Personne B), côté voyageur."""
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .views import api, connected
from .views_providers import traveler_only
from .views_trips import error_lines
from .views_provider import provider_only

STATUS_LABELS = {
    "pending": "En attente",
    "accepted": "Acceptée",
    "refused": "Refusée",
    "cancelled": "Annulée",
}
STATUS_FILTERS = [("", "Toutes")] + list(STATUS_LABELS.items())


@connected
@traveler_only
def booking_new(request, uid):
    ok, provider = api(request, "get", f"/providers/{uid}/")
    if not ok:
        for line in error_lines(provider):
            messages.error(request, line)
        return redirect("provider_list")

    form = {"start_date": "", "end_date": "", "people": "1", "message": ""}
    if request.method == "POST":
        form = {k: (request.POST.get(k) or "").strip() for k in form}
        try:
            people = int(form["people"] or 1)
        except ValueError:
            people = 0
        if people < 1:
            messages.error(request, "Le nombre de personnes doit être au moins 1.")
        else:
            ok, data = api(request, "post", "/bookings/", json={
                "provider_id": uid,
                "start_date": form["start_date"],
                "end_date": form["end_date"],
                "people": people,
                "message": form["message"],
            })
            if ok:
                messages.success(request, "Demande envoyée. Le prestataire va te répondre.")
                return redirect("bookings_list")
            for line in error_lines(data):
                messages.error(request, line)
    return render(request, "bookings/new.html", {"p": provider, "form": form})


@connected
@traveler_only
def bookings_list(request):
    status = request.GET.get("status", "")
    ok, data = api(request, "get", "/bookings/", params={"status": status} if status else None)
    items = []
    if ok:
        items = data
        for b in items:
            b["status_label"] = STATUS_LABELS.get(b.get("status"), b.get("status"))
    else:
        for line in error_lines(data):
            messages.error(request, line)
    return render(request, "bookings/list.html", {
        "bookings": items, "status": status, "filters": STATUS_FILTERS,
    })


@require_POST
@connected
@traveler_only
def booking_cancel(request, bid):
    ok, data = api(request, "post", f"/bookings/{bid}/cancel/")
    if ok:
        messages.success(request, "Demande annulée.")
    else:
        for line in error_lines(data):
            messages.error(request, line)
    return redirect("bookings_list")



@connected
@provider_only
def requests_list(request):
    status = request.GET.get("status", "pending")
    params = {"role": "received"}
    if status in STATUS_LABELS:
        params["status"] = status
    else:
        status = "all"
    ok, data = api(request, "get", "/bookings/", params=params)
    items = []
    if ok:
        items = data
        for b in items:
            b["status_label"] = STATUS_LABELS.get(b.get("status"), b.get("status"))
    else:
        for line in error_lines(data):
            messages.error(request, line)
    return render(request, "bookings/requests.html", {
        "bookings": items, "status": status,
        "filters": [("pending", "En attente"), ("accepted", "Acceptées"),
                    ("refused", "Refusées"), ("cancelled", "Annulées"), ("all", "Toutes")],
    })


@require_POST
@connected
@provider_only
def request_respond(request, bid):
    action = request.POST.get("action")
    if action not in ("accept", "refuse"):
        messages.error(request, "Action inconnue.")
        return redirect("requests_list")
    ok, data = api(request, "post", f"/bookings/{bid}/respond/", json={
        "action": action,
        "message": (request.POST.get("message") or "").strip(),
    })
    if ok:
        messages.success(request, "Demande acceptée." if action == "accept" else "Demande refusée.")
    else:
        for line in error_lines(data):
            messages.error(request, line)
    return redirect("requests_list")