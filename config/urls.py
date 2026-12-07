from django.contrib import admin
from django.urls import path, include

from core.graphql_views import SoukGraphQLView
from core.schema import schema

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.frontend_urls")),
    path("api/v1/", include("core.api_urls")),
    path("api/v1/auth/", include("core.auth_urls")),
    path("api/auth/", include("core.auth_urls")),
    path("graphql/", SoukGraphQLView.as_view(schema=schema)),
]