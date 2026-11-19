
import grpc

from core import tunisovereign_pb2
from core import tunisovereign_pb2_grpc


def simulate_telemetry():

    channel = grpc.insecure_channel("localhost:50051")

    stub = tunisovereign_pb2_grpc.TelemetryServiceStub(channel)

    request = tunisovereign_pb2.TelemetryRequest(
        lot_code="OLIVE-2026-001",
        weight_kg=500,
        acidity=0.8,
        humidity=12.5,
        wholesale_price=13.2
    )

    response = stub.SendTelemetry(request)

    print("Réponse du serveur :", response.message)
    print("Statut :", response.success)

    channel.close()


if __name__ == "__main__":
    simulate_telemetry()
