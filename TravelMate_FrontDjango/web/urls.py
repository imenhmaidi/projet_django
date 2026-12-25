from django.urls import path
from . import views as v

urlpatterns = [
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
]
