
import strawberry
from typing import List
from uuid import UUID
from strawberry.types import Info
from asgiref.sync import sync_to_async
from .models import CooperativeUnit, WarehouseLot
from .models import TelemetryReading
from .loaders import create_lots_loader


@strawberry.type
class WarehouseLotType:
    id: strawberry.ID
    lot_code: str
    product: str
    quantity_kg: float
    harvest_date: str
    farm_gate_price: float


@strawberry.type
class CooperativeType:
    id: strawberry.ID
    name: str
    governorate: str
    max_retention_days: int

    @strawberry.field
    async def lots(self, info: Info) -> List[WarehouseLotType]:
        loader = info.context["lots_by_coop_loader"]
        lots = await loader.load(UUID(str(self.id)))

        return [
            WarehouseLotType(
                id=str(lot.id),
                lot_code=lot.lot_code,
                product=lot.product,
                quantity_kg=lot.quantity_kg,
                harvest_date=str(lot.harvest_date),
                farm_gate_price=lot.farm_gate_price
            )
            for lot in lots
        ]



@strawberry.type
class Query:

    @strawberry.field
    async def cooperatives(self) -> List[CooperativeType]:

        def get_cooperatives():
            return [
                CooperativeType(
                    id=str(coop.id),
                    name=coop.name,
                    governorate=coop.governorate,
                    max_retention_days=coop.max_retention_days
                )
                for coop in CooperativeUnit.objects.all()
            ]

        return await sync_to_async(get_cooperatives)()

    @strawberry.field
    async def lots(self) -> List[WarehouseLotType]:

        def get_lots():
            return [
                WarehouseLotType(
                    id=str(lot.id),
                    lot_code=lot.lot_code,
                    product=lot.product,
                    quantity_kg=lot.quantity_kg,
                    harvest_date=str(lot.harvest_date),
                    farm_gate_price=lot.farm_gate_price
                )
                for lot in WarehouseLot.objects.all()
            ]

        return await sync_to_async(get_lots)()


    @strawberry.field
    def lots(self) -> List[WarehouseLotType]:
        return [
            WarehouseLotType(
                id=str(lot.id),
                lot_code=lot.lot_code,
                product=lot.product,
                quantity_kg=lot.quantity_kg,
                harvest_date=str(lot.harvest_date),
                farm_gate_price=lot.farm_gate_price
            )
            for lot in WarehouseLot.objects.all()
        ]


schema = strawberry.Schema(query=Query)
