from django.contrib import admin
from django.urls import path, include

from core.graphql_views import SoukGraphQLView
from core.schema import schema

urlpatterns = [
    path("admin/", admin.site.urls),

    # API REST principale
    path("api/v1/", include("core.api_urls")),

    # Authentification JWT
    path("api/v1/auth/", include("core.auth_urls")),

    # Anciennes routes d'authentification (compatibilité)
    path("api/auth/", include("core.auth_urls")),

    # GraphQL
    path("graphql/", SoukGraphQLView.as_view(schema=schema)),
]