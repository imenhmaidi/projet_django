"""US15 : créer son profil prestataire avec services, tarifs et disponibilités (Personne B)."""
from datetime import date
from functools import wraps

from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .views import api, connected
from .views_trips import error_lines

SERVICE_TYPES = [("guide", "Guide"), ("chauffeur", "Chauffeur")]
MAX_PERIODS = 20
SERVICES = {
    "guide": [
        ("🏙️", "Visites guidées de la ville"), ("🏛️", "Circuits culturels et historiques"),
        ("🥾", "Randonnées"), ("🍜", "Gastronomie et marchés"), ("📸", "Photographie"),
        ("🌳", "Activités nature"), ("🌃", "Vie nocturne"), ("🛍️", "Accompagnement shopping"),
        ("🗺️", "Excursions à la journée"),
    ],
    "chauffeur": [
        ("✈️", "Transfert aéroport"), ("🚕", "Trajets en ville"),
        ("🗺️", "Excursions à la journée"), ("🛣️", "Longs trajets"),
        ("❄️", "Voiture climatisée"), ("👶", "Siège enfant"),
        ("🚐", "Transport de groupe"), ("🌙", "Service de nuit"),
    ],
}
LANGUAGES = ["Français", "Anglais", "Arabe", "Espagnol", "Allemand", "Italien", "Chinois", "Japonais"]


def build_description(service_type, services, languages, note):
    """Assemble la description : « Services : … », « Langues : … », puis le texte libre."""
    allowed = [label for _, label in SERVICES.get(service_type, [])]
    services = [x for x in services if x in allowed]
    languages = [x for x in languages if x in LANGUAGES]
    lines = []
    if services:
        lines.append("Services : " + ", ".join(services))
    if languages:
        lines.append("Langues : " + ", ".join(languages))
    if note.strip():
        lines.append(note.strip())
    return "\n".join(lines)


def parse_description(text):
    """Opération inverse : retrouve les cases cochées et le texte libre."""
    services, languages, note = [], [], []
    for line in (text or "").splitlines():
        if line.startswith("Services : "):
            services = line[len("Services : "):].split(", ")
        elif line.startswith("Langues : "):
            languages = line[len("Langues : "):].split(", ")
        else:
            note.append(line)
    return services, languages, "\n".join(note).strip()


def provider_only(view):
    """Réservé aux comptes prestataires (rôle lu via /auth/me/)."""
    @wraps(view)
    def wrapper(request, *args, **kw):
        ok, me = api(request, "get", "/auth/me/")
        if not ok or me.get("role") != "provider":
            messages.error(request, "Cette page est réservée aux prestataires.")
            return redirect("feed")
        request.me = me
        return view(request, *args, **kw)
    return wrapper


def patch_me(request, body, success):
    ok, data = api(request, "patch", "/auth/me/", json=body)
    if ok:
        messages.success(request, success)
    else:
        for line in error_lines(data):
            messages.error(request, line)
    return ok


@connected
@provider_only
def provider_profile(request):
    me = request.me
    if request.method == "POST":
        post = request.POST
        try:
            rate = int((post.get("daily_rate") or "0").strip() or 0)
        except ValueError:
            rate = None
        if rate is None or rate < 0:
            messages.error(request, "Le tarif journalier doit être un nombre positif.")
        else:
            body = {
                "service_type": post.get("service_type", ""),
                "service_description": build_description(
                    post.get("service_type", ""), post.getlist("services"),
                    post.getlist("languages"), post.get("service_note") or ""),
                "service_location": (post.get("service_location") or "").strip(),
                "phone": (post.get("phone") or "").strip(),
                "daily_rate": rate,
            }
            if patch_me(request, body, "Profil professionnel enregistré."):
                return redirect("provider_profile")
            me = {**me, **body}  # on réaffiche ce que l'utilisateur a saisi

    chosen_services, chosen_languages, note = parse_description(me.get("service_description"))
    return render(request, "provider/profile.html", {
        "me": me, "service_types": SERVICE_TYPES, "periods": me.get("availabilities") or [],
        "max_periods": MAX_PERIODS,
        "service_groups": SERVICES, "languages": LANGUAGES,
        "chosen_services": chosen_services, "chosen_languages": chosen_languages,
        "service_note": note,
    })


@require_POST
@connected
@provider_only
def period_add(request):
    periods = list(request.me.get("availabilities") or [])
    try:
        start = date.fromisoformat(request.POST.get("start", ""))
        end = date.fromisoformat(request.POST.get("end", ""))
    except ValueError:
        messages.error(request, "Choisis une date de début et une date de fin.")
        return redirect("provider_profile")
    if end < start:
        messages.error(request, "La date de fin doit être après la date de début.")
    elif len(periods) >= MAX_PERIODS:
        messages.error(request, f"{MAX_PERIODS} périodes maximum.")
    else:
        periods.append({"start": start.isoformat(), "end": end.isoformat()})
        patch_me(request, {"availabilities": periods}, "Disponibilité ajoutée.")
    return redirect("provider_profile")


@require_POST
@connected
@provider_only
def period_delete(request, i):
    periods = list(request.me.get("availabilities") or [])
    if not 0 <= i < len(periods):
        raise Http404("Période introuvable")
    periods.pop(i)
    patch_me(request, {"availabilities": periods}, "Disponibilité supprimée.")
    return redirect("provider_profile")