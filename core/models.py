
import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings


class StakeholderUser(AbstractUser):
    class Role(models.TextChoices):
        COOP_MEMBER = "COOP_MEMBER", "Fallah / Coop member"
        REGIONAL_AUDITOR = "REGIONAL_AUDITOR", "Auditeur régional"
        NATIONAL_ADMIN = "NATIONAL_ADMIN", "Admin national"
        AGENT_SERVICE = "AGENT_SERVICE", "Agent IA / service MCP"

    role = models.CharField(max_length=24, choices=Role.choices, default=Role.COOP_MEMBER)
    governorate = models.CharField(max_length=64, db_index=True, default="Sfax")
    wallet_address = models.CharField(max_length=42, blank=True, null=True)
    preferred_dialect = models.CharField(max_length=16, default="ar-TN")


class CooperativeUnit(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    governorate = models.CharField(max_length=64, db_index=True)
    max_retention_days = models.PositiveIntegerField(default=45)
    contract_address = models.CharField(max_length=42, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class WarehouseLot(models.Model):
    class Product(models.TextChoices):
        OLIVE_OIL = "OLIVE_OIL", "Huile d'olive"
        DATES = "DATES", "Dattes"
        CEREALS = "CEREALS", "Céréales"

    coop = models.ForeignKey(CooperativeUnit, on_delete=models.CASCADE, related_name="lots")
    owner = models.ForeignKey(StakeholderUser, on_delete=models.CASCADE, related_name="owned_lots")
    lot_code = models.CharField(max_length=32, unique=True)
    product = models.CharField(max_length=16, choices=Product.choices)
    quantity_kg = models.FloatField()
    harvest_date = models.DateField()
    farm_gate_price = models.FloatField(help_text="TND/kg payé au producteur")

    def __str__(self):
        return self.lot_code


class TelemetryReading(models.Model):
    class MetricType(models.TextChoices):
        WEIGHT = "WEIGHT", "Poids (kg)"
        ACIDITY = "ACIDITY", "Acidité (%)"
        HUMIDITY = "HUMIDITY", "Humidité (%)"
        WHOLESALE_PRICE = "PRICE", "Prix de gros (TND/kg)"

    lot = models.ForeignKey(WarehouseLot, on_delete=models.CASCADE, related_name="readings")
    timestamp = models.DateTimeField(db_index=True)
    metric_type = models.CharField(max_length=16, choices=MetricType.choices)
    value = models.FloatField()
    ingestion_protocol = models.CharField(max_length=16, default="gRPC")

    class Meta:
        indexes = [models.Index(fields=["lot", "metric_type", "-timestamp"])]


class AnomalyEvent(models.Model):
    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        CRITICAL = "CRITICAL", "Hoarding / price spike"

    lot = models.ForeignKey(WarehouseLot, on_delete=models.CASCADE, related_name="anomalies")
    detected_at = models.DateTimeField(auto_now_add=True)
    anomaly_type = models.CharField(max_length=64)
    severity = models.CharField(max_length=16, choices=Severity.choices)
    isolation_forest_score = models.FloatField()


class OnChainZKReceipt(models.Model):
    report_id = models.CharField(max_length=66, unique=True)
    commitment = models.CharField(max_length=66)
    salt = models.CharField(max_length=64, blank=True, default="")
    proof_digest = models.CharField(max_length=66)

    tx_hash = models.CharField(max_length=66, unique=True)
    contract_address = models.CharField(max_length=42)

    chain_id = models.PositiveBigIntegerField()
    block_number = models.PositiveBigIntegerField()

    submitted_by = models.ForeignKey(
        StakeholderUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="onchain_receipts"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Receipt {self.report_id}"


class AgentExecution(models.Model):

    class Status(models.TextChoices):
        RUNNING = "RUNNING", "Running"
        PENDING_REVIEW = "PENDING_REVIEW", "Pending Review"
        NEEDS_DATA = "NEEDS_DATA", "Needs Data"
        WAITING_INTEGRATION = "WAITING_INTEGRATION", "Waiting for Integration"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"
        REJECTED = "REJECTED", "Rejected"

    thread_id = models.CharField(
        max_length=64,
        unique=True,
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="agent_executions",
    )

    governorate = models.CharField(
        max_length=64,
        db_index=True,
    )

    lot_code = models.CharField(
        max_length=32,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.RUNNING,
        db_index=True,
    )

    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_agent_executions",
    )

    review_approved = models.BooleanField(
        null=True,
        blank=True,
    )

    review_comment = models.TextField(
        blank=True,
        default="",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Agent execution {self.thread_id} - {self.status}"
