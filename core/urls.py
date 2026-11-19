
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    RegisterView,
    LoginView,
    CooperativeUnitViewSet,
    WarehouseLotViewSet,
    TelemetryReadingViewSet,
    AnomalyEventViewSet
)


router = DefaultRouter()

router.register(
    "cooperatives",
    CooperativeUnitViewSet,
    basename="cooperative"
)

router.register(
    "lots",
    WarehouseLotViewSet,
    basename="lot"
)

router.register(
    "telemetry",
    TelemetryReadingViewSet,
    basename="telemetry"
)

router.register(
    "anomalies",
    AnomalyEventViewSet,
    basename="anomaly"
)


urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("refresh/", TokenRefreshView.as_view(), name="token_refresh"),

    path("", include(router.urls)),
]
