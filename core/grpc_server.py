
import os
import math
from concurrent import futures

import grpc

# Initialize Django
os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings"
)

import django
from django.apps import apps

if not apps.ready:
    django.setup()

from django.db import transaction
from django.utils import timezone

from core.models import WarehouseLot, TelemetryReading

from . import tunisovereign_pb2
from . import tunisovereign_pb2_grpc


class TelemetryService(
    tunisovereign_pb2_grpc.TelemetryServiceServicer
):

    def SendTelemetry(self, request, context):
        """
        Receives gRPC telemetry and stores the four measurements
        in PostgreSQL.
        """

        lot_code = request.lot_code.strip()

        # 1. Validate lot code
        if not lot_code:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("Lot code is required.")

            return tunisovereign_pb2.TelemetryResponse(
                success=False,
                message="Lot code is required."
            )

        # 2. Find the agricultural lot
        try:
            lot = WarehouseLot.objects.get(
                lot_code=lot_code
            )

        except WarehouseLot.DoesNotExist:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(
                f"Lot {lot_code} was not found."
            )

            return tunisovereign_pb2.TelemetryResponse(
                success=False,
                message=f"Lot {lot_code} not found."
            )

        # 3. Prepare incoming measurements
        measurements = [
            (
                TelemetryReading.MetricType.WEIGHT,
                float(request.weight_kg),
            ),
            (
                TelemetryReading.MetricType.ACIDITY,
                float(request.acidity),
            ),
            (
                TelemetryReading.MetricType.HUMIDITY,
                float(request.humidity),
            ),
            (
                TelemetryReading.MetricType.WHOLESALE_PRICE,
                float(request.wholesale_price),
            ),
        ]

        # 4. Validate measurements
        for metric_type, value in measurements:

            if not math.isfinite(value) or value < 0:
                context.set_code(
                    grpc.StatusCode.INVALID_ARGUMENT
                )
                context.set_details(
                    f"Invalid value for {metric_type}."
                )

                return tunisovereign_pb2.TelemetryResponse(
                    success=False,
                    message=f"Invalid measurement: {metric_type}"
                )

        if (
            request.weight_kg <= 0
            or request.wholesale_price <= 0
        ):
            context.set_code(
                grpc.StatusCode.INVALID_ARGUMENT
            )
            context.set_details(
                "Weight and wholesale price must be positive."
            )

            return tunisovereign_pb2.TelemetryResponse(
                success=False,
                message="Weight and wholesale price must be positive."
            )

        # 5. Save all measurements atomically
        try:
            timestamp = timezone.now()

            with transaction.atomic():

                readings = [
                    TelemetryReading(
                        lot=lot,
                        timestamp=timestamp,
                        metric_type=metric_type,
                        value=value,
                        ingestion_protocol="gRPC",
                    )
                    for metric_type, value in measurements
                ]

                TelemetryReading.objects.bulk_create(
                    readings
                )

            print("\nNew telemetry stored successfully!")
            print("Lot:", lot_code)

            for metric_type, value in measurements:
                print(f"{metric_type}: {value}")

            return tunisovereign_pb2.TelemetryResponse(
                success=True,
                message=(
                    f"Four telemetry measurements stored "
                    f"successfully for {lot_code}."
                )
            )

        except Exception as error:
            print("Telemetry database error:", error)

            context.set_code(
                grpc.StatusCode.INTERNAL
            )
            context.set_details(
                "Unable to save telemetry in PostgreSQL."
            )

            return tunisovereign_pb2.TelemetryResponse(
                success=False,
                message="Database persistence failed."
            )


def serve():

    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10)
    )

    tunisovereign_pb2_grpc.add_TelemetryServiceServicer_to_server(
        TelemetryService(),
        server
    )

    port = server.add_insecure_port("[::]:50051")

    if port == 0:
        raise RuntimeError(
            "Unable to bind gRPC server to port 50051."
        )

    server.start()

    print(
        f"gRPC server started on port {port}."
    )

    try:
        server.wait_for_termination()

    except KeyboardInterrupt:
        print("Stopping gRPC server...")
        server.stop(grace=5)


if __name__ == "__main__":
    serve()
