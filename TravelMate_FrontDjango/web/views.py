import json
from functools import wraps
import requests
from django.conf import settings
from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST


class Expired(Exception):
    pass


def api(request, method, path, **kw):
    token = request.session.get("token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        r = requests.request(method, settings.API_URL + path, headers=headers, timeout=30, **kw)
        data = r.json() if r.content else {}
    except (requests.RequestException, ValueError):
        return False, {"error": "Erreur API : vérifie le backend (port 8000)."}
    if r.status_code == 401 and token:
        raise Expired
    return r.ok, data


def call(request, method, path, default=None, **kw):
    """Comme api(), mais affiche l'erreur et renvoie default."""
    ok, data = api(request, method, path, **kw)
    if ok:
        return data
    text = (data.get("error") or data.get("detail") or str(data)) if isinstance(data, dict) else str(data)
    messages.error(request, text)
    return default


def connected(view):
    @wraps(view)
    def wrapper(request, *args, **kw):
        if not request.session.get("token"):
            return redirect("login")
        try:
            return view(request, *args, **kw)
        except Expired:
            request.session.flush()
            return redirect("login")
    return wrapper


def back(request):
    url = request.META.get("HTTP_REFERER", "")
    ok = url_has_allowed_host_and_scheme(url, {request.get_host()})
    return redirect(url if ok else "feed")


def authenticate(request, template, path, fields):
    if request.method == "POST":
        data = call(request, "post", path, json={f: request.POST.get(f) for f in fields})
        if data:
            request.session["token"] = data["tokens"]["access"]
            request.session["name"] = data["user"]["full_name"]
            request.session["role"] = data["user"]["role"]
            return redirect("feed")
    return render(request, template)


def login(request):
    return authenticate(request, "login.html", "/auth/login/", ("email", "password"))


def register(request):
    return authenticate(request, "register.html", "/auth/register/",
                        ("full_name", "email", "password", "role"))


@require_POST
def logout(request):
    request.session.flush()
    return redirect("login")


@connected
def feed(request):
    if request.method == "POST":
        image = request.FILES.get("image")
        files = {"image": (image.name, image, image.content_type)} if image else None
        call(request, "post", "/posts/", files=files, data={
            "text": request.POST.get("text", ""),
            "destination": request.POST.get("destination", "")})
        return redirect("feed")
    return render(request, "feed.html", {
        "posts": call(request, "get", "/posts/", []),
        "suggestions": call(request, "get", "/auth/suggestions/", []),
        "following": call(request, "get", "/auth/following/", [])})


@connected
def post_detail(request, pid):
    posts = call(request, "get", "/posts/?limit=50", [])
    post = next((p for p in posts if str(p.get("id")) == pid), None)
    if not post:
        raise Http404("Publication introuvable")
    return render(request, "post.html", {"p": post})


@require_POST
@connected
def post_action(request, pid, kind):
    if kind not in ("like", "save", "share"):
        raise Http404
    if call(request, "post", f"/posts/{pid}/{kind}/") is not None and kind == "share":
        messages.success(request, "Publication partagée.")
    return back(request)


@require_POST
@connected
def comment(request, pid):
    call(request, "post", f"/posts/{pid}/comments/", json={"text": request.POST.get("text", "")})
    return back(request)


@require_POST
@connected
def follow(request, uid):
    call(request, "post", f"/auth/{uid}/follow/")
    return back(request)


PREFERENCES = [
    "Randonnée", "Plage", "Culture",
    "Gastronomie", "Aventure", "Villes",
    "Nature", "Détente", "Road trip",
    "Petit budget", "Confort", "Voyage en groupe",
    "Voyage en solo", "Vie nocturne",
]


@connected
def profile(request):
    if request.method == "POST":
        prefs = request.POST.getlist("preferences")
        body = {
            "full_name": request.POST.get("full_name", ""),
            "bio": request.POST.get("bio", ""),
            "city": request.POST.get("city", ""),
            "country": request.POST.get("country", ""),
            "preferences": ", ".join(prefs),
        }
        if call(request, "patch", "/auth/me/", json=body) is not None:
            request.session["name"] = body["full_name"]
            messages.success(request, "Profil enregistré.")
        return redirect("profile")
    u = call(request, "get", "/auth/me/", {})
    raw_prefs = u.get("preferences") or ""
    if isinstance(raw_prefs, list):
        selected = [p.strip() for p in raw_prefs if p]
    else:
        selected = [p.strip() for p in str(raw_prefs).split(",") if p.strip()]
    return render(request, "profile.html", {
        "u": u,
        "all_preferences": PREFERENCES,
        "selected_preferences": selected,
    })


@require_POST
@connected
def chatbot(request):
    ok, data = api(request, "post", "/chatbot/", json={"messages": json.loads(request.body)["messages"]})
    return JsonResponse({"reply": data.get("reply") if ok else "L’assistant est indisponible."})
