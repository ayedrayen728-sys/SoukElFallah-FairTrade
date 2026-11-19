
from rest_framework import viewsets, generics, permissions
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import (
    StakeholderUser,
    CooperativeUnit,
    WarehouseLot,
    TelemetryReading,
    AnomalyEvent
)

from .serializers import (
    RegisterSerializer,
    SoukTokenObtainPairSerializer,
    CooperativeUnitSerializer,
    WarehouseLotSerializer,
    TelemetryReadingSerializer,
    AnomalyEventSerializer
)

from .permissions import (
    IsStakeholder,
    IsAdminOrReadOnly,
    IsLotOwnerOrAdminOrAuditor
)


# AUTHENTICATION

class RegisterView(generics.CreateAPIView):
    queryset = StakeholderUser.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class LoginView(TokenObtainPairView):
    serializer_class = SoukTokenObtainPairSerializer


# COOPERATIVES

class CooperativeUnitViewSet(viewsets.ModelViewSet):
    serializer_class = CooperativeUnitSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user

        if user.role == StakeholderUser.Role.NATIONAL_ADMIN:
            return CooperativeUnit.objects.all()

        return CooperativeUnit.objects.filter(
            governorate=user.governorate
        )


# WAREHOUSE LOTS

class WarehouseLotViewSet(viewsets.ModelViewSet):
    serializer_class = WarehouseLotSerializer
    permission_classes = [IsLotOwnerOrAdminOrAuditor]

    def get_queryset(self):
        user = self.request.user

        if user.role == StakeholderUser.Role.NATIONAL_ADMIN:
            return WarehouseLot.objects.all()

        if user.role == StakeholderUser.Role.REGIONAL_AUDITOR:
            return WarehouseLot.objects.filter(
                coop__governorate=user.governorate
            )

        return WarehouseLot.objects.filter(owner=user)

    def perform_create(self, serializer):
        coop = serializer.validated_data["coop"]
        user = self.request.user

        if (
            user.role == StakeholderUser.Role.COOP_MEMBER
            and coop.governorate != user.governorate
        ):
            raise ValidationError(
                "Vous ne pouvez pas créer un lot dans une autre région."
            )

        serializer.save(owner=user)


# TELEMETRY

class TelemetryReadingViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TelemetryReadingSerializer
    permission_classes = [IsStakeholder]

    def get_queryset(self):
        user = self.request.user

        if user.role == StakeholderUser.Role.NATIONAL_ADMIN:
            return TelemetryReading.objects.all()

        if user.role == StakeholderUser.Role.REGIONAL_AUDITOR:
            return TelemetryReading.objects.filter(
                lot__coop__governorate=user.governorate
            )

        return TelemetryReading.objects.filter(
            lot__owner=user
        )


# ANOMALIES

class AnomalyEventViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AnomalyEventSerializer
    permission_classes = [IsStakeholder]

    def get_queryset(self):
        user = self.request.user

        if user.role == StakeholderUser.Role.NATIONAL_ADMIN:
            return AnomalyEvent.objects.all()

        if user.role == StakeholderUser.Role.REGIONAL_AUDITOR:
            return AnomalyEvent.objects.filter(
                lot__coop__governorate=user.governorate
            )

        return AnomalyEvent.objects.filter(
            lot__owner=user
        )
