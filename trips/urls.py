from django.urls import path

from .views import TripDetailView, TripExploreView, TripListView

urlpatterns = [
    path("", TripListView.as_view()),
    path("explore/", TripExploreView.as_view()),
    path("<str:trip_id>/", TripDetailView.as_view()),
]