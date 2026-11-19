
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import (
    StakeholderUser,
    CooperativeUnit,
    WarehouseLot,
    TelemetryReading,
    AnomalyEvent
)


# =========================
# AUTHENTICATION SERIALIZERS
# =========================

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    class Meta:
        model = StakeholderUser
        fields = (
            "id", "username", "email", "password",
            "governorate", "wallet_address", "preferred_dialect"
        )

    def create(self, validated_data):
        return StakeholderUser.objects.create_user(
            role=StakeholderUser.Role.COOP_MEMBER,
            **validated_data
        )


class SoukTokenObtainPairSerializer(TokenObtainPairSerializer):

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["governorate"] = user.governorate
        token["wallet_address"] = user.wallet_address or ""
        return token


# =========================
# BUSINESS SERIALIZERS
# =========================

class CooperativeUnitSerializer(serializers.ModelSerializer):

    class Meta:
        model = CooperativeUnit
        fields = "__all__"
        read_only_fields = ("id", "created_at")


class WarehouseLotSerializer(serializers.ModelSerializer):

    class Meta:
        model = WarehouseLot
        fields = "__all__"
        read_only_fields = ("owner",)


class TelemetryReadingSerializer(serializers.ModelSerializer):

    class Meta:
        model = TelemetryReading
        fields = "__all__"


class AnomalyEventSerializer(serializers.ModelSerializer):

    class Meta:
        model = AnomalyEvent
        fields = "__all__"
        read_only_fields = ("detected_at",)
