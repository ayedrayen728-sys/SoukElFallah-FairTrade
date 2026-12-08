
from datetime import date, timedelta
from django.utils import timezone
from django.db import transaction
from core.models import StakeholderUser, CooperativeUnit, WarehouseLot, TelemetryReading, AnomalyEvent, AgentExecution


@transaction.atomic
def populate():
    user = StakeholderUser.objects.get(username="nassif")

    cooperatives = [
        ("DEMO - Cooperative Sfax", "Sfax"),
        ("DEMO - Cooperative Sousse", "Sousse"),
        ("DEMO - Cooperative Kairouan", "Kairouan"),
    ]

    coop_objects = {}
    for name, governorate in cooperatives:
        coop_objects[governorate], _ = CooperativeUnit.objects.get_or_create(
            name=name,
            defaults={"governorate": governorate, "max_retention_days": 45},
        )

    lots_data = [
        ("DEMO-OLIVE-001", "Sfax", "OLIVE_OIL", 2400, 18.5),
        ("DEMO-OLIVE-002", "Sfax", "OLIVE_OIL", 1800, 19.2),
        ("DEMO-DATES-001", "Sousse", "DATES", 3200, 8.4),
        ("DEMO-DATES-002", "Sousse", "DATES", 2100, 9.1),
        ("DEMO-CEREAL-001", "Kairouan", "CEREALS", 5000, 1.8),
        ("DEMO-CEREAL-002", "Kairouan", "CEREALS", 3700, 2.0),
    ]

    lots = {}
    for code, governorate, product, quantity, price in lots_data:
        lot, _ = WarehouseLot.objects.get_or_create(
            lot_code=code,
            defaults={
                "coop": coop_objects[governorate],
                "owner": user,
                "product": product,
                "quantity_kg": quantity,
                "harvest_date": date.today() - timedelta(days=20),
                "farm_gate_price": price,
            },
        )
        lots[code] = lot

    for code, lot in lots.items():
        readings = [
            ("WEIGHT", lot.quantity_kg),
            ("HUMIDITY", 12.5),
            ("ACIDITY", 0.7 if lot.product == "OLIVE_OIL" else 0.0),
            ("PRICE", lot.farm_gate_price * 1.30),
        ]

        for metric, value in readings:
            TelemetryReading.objects.get_or_create(
                lot=lot,
                metric_type=metric,
                timestamp__date=timezone.localdate(),
                defaults={
                    "timestamp": timezone.now(),
                    "value": value,
                    "ingestion_protocol": "DEMO",
                },
            )

    anomalies = [
        ("DEMO-OLIVE-001", "DEMO_PRICE_SPIKE_GT_25", "CRITICAL", 0.91),
        ("DEMO-DATES-001", "DEMO_STORAGE_WARNING", "MEDIUM", 0.72),
        ("DEMO-CEREAL-001", "DEMO_STOCK_VARIATION", "LOW", 0.43),
    ]

    for code, anomaly_type, severity, score in anomalies:
        AnomalyEvent.objects.get_or_create(
            lot=lots[code],
            anomaly_type=anomaly_type,
            defaults={
                "severity": severity,
                "isolation_forest_score": score,
            },
        )

    AgentExecution.objects.get_or_create(
        thread_id="DEMO-AGENT-EXECUTION-001",
        defaults={
            "owner": user,
            "governorate": "Sfax",
            "lot_code": "DEMO-OLIVE-001",
            "status": "COMPLETED",
            "review_approved": True,
            "review_comment": "Simulation de demonstration uniquement",
        },
    )

    print("DEMO DATA CREATED")
    print("Cooperatives:", CooperativeUnit.objects.filter(name__startswith="DEMO -").count())
    print("Lots:", WarehouseLot.objects.filter(owner=user, lot_code__startswith="DEMO-").count())
    print("Telemetry:", TelemetryReading.objects.filter(lot__owner=user, ingestion_protocol="DEMO").count())
    print("Anomalies:", AnomalyEvent.objects.filter(lot__owner=user, anomaly_type__startswith="DEMO_").count())
    print("Agent executions:", AgentExecution.objects.filter(owner=user, thread_id__startswith="DEMO-").count())


populate()
