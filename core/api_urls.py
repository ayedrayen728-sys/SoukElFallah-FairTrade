
from django.urls import path
from rest_framework.routers import DefaultRouter

from .ml.api_views import MLReportView

from .views import (
    CooperativeUnitViewSet,
    WarehouseLotViewSet,
    TelemetryReadingViewSet,
    AnomalyEventViewSet,
)

from .agent.api_views import (
    AgentRunView,
    AgentResumeView,
    AgentStatusView,
)


router = DefaultRouter()

router.register(
    "cooperatives",
    CooperativeUnitViewSet,
    basename="cooperative",
)

router.register(
    "lots",
    WarehouseLotViewSet,
    basename="lot",
)

router.register(
    "telemetry",
    TelemetryReadingViewSet,
    basename="telemetry",
)

router.register(
    "anomalies",
    AnomalyEventViewSet,
    basename="anomaly",
)


urlpatterns = router.urls + [

    # Machine Learning API
    path(
        "ml/report/",
        MLReportView.as_view(),
        name="ml-report",
    ),

    # LangGraph Agent API
    path(
        "agent/run/",
        AgentRunView.as_view(),
        name="agent-run",
    ),

    # Human-in-the-Loop API
    path(
        "agent/resume/",
        AgentResumeView.as_view(),
        name="agent-resume",
    ),

    # Agent Execution Status API
    path(
        "agent/status/",
        AgentStatusView.as_view(),
        name="agent-status",
    ),
]
