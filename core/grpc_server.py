
from concurrent import futures
import grpc

from . import tunisovereign_pb2
from . import tunisovereign_pb2_grpc


class TelemetryService(
    tunisovereign_pb2_grpc.TelemetryServiceServicer
):

    def SendTelemetry(self, request, context):

        print("Nouvelle télémétrie reçue :")
        print("Lot :", request.lot_code)
        print("Poids :", request.weight_kg, "kg")
        print("Acidité :", request.acidity, "%")
        print("Humidité :", request.humidity, "%")
        print("Prix de gros :", request.wholesale_price, "TND/kg")

        return tunisovereign_pb2.TelemetryResponse(
            success=True,
            message="Telemetry received successfully"
        )


def serve():

    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10)
    )

    tunisovereign_pb2_grpc.add_TelemetryServiceServicer_to_server(
        TelemetryService(),
        server
    )

    server.add_insecure_port("[::]:50051")

    server.start()

    print("Serveur gRPC démarré sur le port 50051")

    server.wait_for_termination()


if __name__ == "__main__":
    serve()
