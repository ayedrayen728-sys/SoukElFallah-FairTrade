from rest_framework.routers import DefaultRouter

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

urlpatterns = router.urls