from rest_framework.routers import DefaultRouter
from django.urls import path
from .ml.api_views import MLReportView
from .views import (
    CooperativeUnitViewSet,
    WarehouseLotViewSet,
    TelemetryReadingViewSet,
    AnomalyEventViewSet
)

router = DefaultRouter()

router.register("cooperatives", CooperativeUnitViewSet, basename="cooperative")
router.register("lots", WarehouseLotViewSet, basename="lot")
router.register("telemetry", TelemetryReadingViewSet, basename="telemetry")
router.register("anomalies", AnomalyEventViewSet, basename="anomaly")

urlpatterns = router.urls + [
    path("ml/report/", MLReportView.as_view(), name="ml-report"),
]