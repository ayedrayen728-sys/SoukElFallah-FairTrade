
from strawberry.dataloader import DataLoader
from asgiref.sync import sync_to_async

from .models import WarehouseLot


async def load_lots_by_coop(coop_ids):
    def get_lots():
        lots = WarehouseLot.objects.filter(
            coop_id__in=coop_ids
        ).select_related("coop", "owner")

        result = {coop_id: [] for coop_id in coop_ids}

        for lot in lots:
            result[lot.coop_id].append(lot)

        return [result[coop_id] for coop_id in coop_ids]

    return await sync_to_async(get_lots)()


def create_lots_loader():
    return DataLoader(load_fn=load_lots_by_coop)
