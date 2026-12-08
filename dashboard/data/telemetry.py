
import os
import sys
from pathlib import Path

import pandas as pd


# Django project configuration
PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings"
)


def setup_django():
    """Initialize Django before accessing its models."""

    import django
    from django.apps import apps

    if not apps.ready:
        django.setup()


def generate_telemetry_data():
    """
    Retrieve real agricultural price readings from PostgreSQL.

    One record is generated per lot and per day:
    - Average wholesale price for that day
    - Registered lot quantity
    - Product
    - Governorate

    No synthetic data is generated.
    """

    columns = [
        "date",
        "product",
        "governorate",
        "price",
        "quantity",
    ]

    product_labels = {
        "OLIVE_OIL": "Olive Oil",
        "DATES": "Dates",
        "CEREALS": "Cereals",
    }

    try:
        setup_django()

        from django.db.models import Avg
        from django.db.models.functions import TruncDate

        from core.models import TelemetryReading

        # Retrieve actual wholesale price measurements
        readings = (
            TelemetryReading.objects
            .filter(
                metric_type=(
                    TelemetryReading.MetricType.WHOLESALE_PRICE
                )
            )
            .annotate(
                reading_date=TruncDate("timestamp")
            )
            .values(
                "reading_date",
                "lot__lot_code",
                "lot__product",
                "lot__quantity_kg",
                "lot__coop__governorate",
            )
            .annotate(
                average_price=Avg("value")
            )
            .order_by(
                "reading_date",
                "lot__product",
                "lot__lot_code",
            )
        )

        records = []

        for reading in readings:

            if reading["average_price"] is None:
                continue

            product_code = reading["lot__product"]

            records.append({
                "date": reading["reading_date"],
                "product": product_labels.get(
                    product_code,
                    product_code,
                ),
                "governorate": reading[
                    "lot__coop__governorate"
                ],
                "price": float(
                    reading["average_price"]
                ),
                "quantity": float(
                    reading["lot__quantity_kg"]
                ),
            })

        # Return an empty dataset if no real readings exist
        if not records:
            return pd.DataFrame(columns=columns)

        return pd.DataFrame(
            records,
            columns=columns,
        )

    except Exception as error:
        raise RuntimeError(
            "Unable to retrieve telemetry from PostgreSQL. "
            "Check Docker, Django database settings and migrations."
        ) from error
