from django.urls import path

from .frontend_views import dashboard, frontend_login, frontend_logout

urlpatterns = [
    path("", dashboard, name="dashboard"),
    path("login/", frontend_login, name="frontend_login"),
    path("logout/", frontend_logout, name="logout"),
]
