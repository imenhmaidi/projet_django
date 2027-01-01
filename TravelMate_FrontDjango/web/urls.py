from django.urls import path

from . import views as v
from . import views_trips as t
from . import views_destinations as dv
from . import views_itineraries as iv
from . import views_provider as pv
from . import views_providers as pr
from . import views_bookings as bk
from . import views_reviews as rw

urlpatterns = [
    # --- Personne A ---
    path("", v.feed, name="feed"),
    path("login/", v.login, name="login"),
    path("register/", v.register, name="register"),
    path("logout/", v.logout, name="logout"),
    path("profile/", v.profile, name="profile"),
    path("posts/<str:pid>/", v.post_detail, name="post"),
    path("posts/<str:pid>/comment/", v.comment, name="comment"),
    path("posts/<str:pid>/<str:kind>/", v.post_action, name="action"),
    path("follow/<str:uid>/", v.follow, name="follow"),
    path("chatbot/", v.chatbot, name="chatbot"),

    # --- Personne B : voyages (US05, US06) ---
    path("trips/", t.trip_list, name="trips"),
    path("trips/new/", t.trip_new, name="trip_new"),
    path("trips/explore/", t.trip_explore, name="trip_explore"),
    path("trips/<str:tid>/edit/", t.trip_edit, name="trip_edit"),
    path("trips/<str:tid>/delete/", t.trip_delete, name="trip_delete"),

    # --- Personne B : itinéraire détaillé (US14) ---
    path("trips/<str:tid>/itinerary/", iv.itinerary, name="itinerary"),
    path("trips/<str:tid>/itinerary/create/", iv.itinerary_create, name="itinerary_create"),
    path("trips/<str:tid>/itinerary/delete/", iv.itinerary_delete, name="itinerary_delete"),
    path("trips/<str:tid>/itinerary/day/add/", iv.day_add, name="day_add"),
    path("trips/<str:tid>/itinerary/day/<int:d>/delete/", iv.day_delete, name="day_delete"),
    path("trips/<str:tid>/itinerary/day/<int:d>/stop/add/", iv.stop_add, name="stop_add"),
    path("trips/<str:tid>/itinerary/day/<int:d>/stop/<int:s>/delete/", iv.stop_delete, name="stop_delete"),
    path("trips/<str:tid>/itinerary/day/<int:d>/stop/<int:s>/status/", iv.stop_status, name="stop_status"),
    path("trips/<str:tid>/itinerary/day/<int:d>/stop/<int:s>/move/<str:direction>/", iv.stop_move, name="stop_move"),

    # --- Personne B : consulter les destinations (US08) ---
    path("destinations/", dv.dest_list, name="dest_list"),
    path("destinations/<slug:slug>/", dv.dest_detail, name="dest_detail"),

    # --- Personne B : gestion des destinations (US07, administrateur) ---
    path("manage/destinations/", dv.dest_manage, name="dest_manage"),
    path("manage/destinations/new/", dv.dest_new, name="dest_new"),
    path("manage/destinations/<slug:slug>/edit/", dv.dest_edit, name="dest_edit"),
    path("manage/destinations/<slug:slug>/delete/", dv.dest_delete, name="dest_delete"),

    path("provider/profile/", pv.provider_profile, name="provider_profile"),
    path("provider/availability/add/", pv.period_add, name="period_add"),
    path("provider/availability/<int:i>/delete/", pv.period_delete, name="period_delete"),
    path("providers/", pr.provider_list, name="provider_list"),
    path("providers/<str:uid>/", pr.provider_detail, name="provider_detail"),
    path("providers/<str:uid>/book/", bk.booking_new, name="booking_new"),
    path("bookings/", bk.bookings_list, name="bookings_list"),
    path("bookings/<str:bid>/cancel/", bk.booking_cancel, name="booking_cancel"),

    path("provider/requests/", bk.requests_list, name="requests_list"),
    path("provider/requests/<str:bid>/respond/", bk.request_respond, name="request_respond"),

    path("reviews/received/", rw.reviews_received, name="reviews_received"),
    path("reviews/<str:rid>/delete/", rw.review_delete, name="review_delete"),
    path("reviews/<str:target_type>/<str:target_id>/", rw.reviews_page, name="reviews_page"),
    path("reviews/<str:target_type>/<str:target_id>/save/", rw.review_save, name="review_save"),
]
