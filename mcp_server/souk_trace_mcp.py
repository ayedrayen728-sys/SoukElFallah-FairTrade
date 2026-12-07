
import os
import json
import django
from decimal import Decimal

# Configuration de Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

# Importations
from asgiref.sync import sync_to_async
from mcp.server.fastmcp import FastMCP
from django.db.models import Avg, Count
from core.models import WarehouseLot, AnomalyEvent

# Creation du serveur MCP
mcp = FastMCP("SoukTraceMCP")


# ==========================================
# FONCTIONS SYNCHRONES : ACCES A LA BASE
# ==========================================

def _get_market_prices():
    prices = (
        WarehouseLot.objects
        .values("product")
        .annotate(
            average_price=Avg("farm_gate_price"),
            number_of_lots=Count("id")
        )
    )

    return json.dumps(
        list(prices),
        ensure_ascii=False,
        default=str
    )


def _get_warehouse_lots():
    lots = WarehouseLot.objects.select_related("coop").all()

    data = [
        {
            "lot_code": lot.lot_code,
            "product": lot.product,
            "quantity_kg": lot.quantity_kg,
            "harvest_date": str(lot.harvest_date),
            "farm_gate_price": lot.farm_gate_price,
            "cooperative": lot.coop.name,
            "governorate": lot.coop.governorate
        }
        for lot in lots
    ]

    return json.dumps(
        data,
        ensure_ascii=False,
        default=str
    )


def _detect_hoarding(product=""):
    anomalies = AnomalyEvent.objects.filter(
        anomaly_type__in=["HOARDING", "PRICE_SPIKE"]
    ).select_related("lot")

    if product:
        anomalies = anomalies.filter(lot__product=product)

    data = [
        {
            "lot_code": anomaly.lot.lot_code,
            "product": anomaly.lot.product,
            "anomaly_type": anomaly.anomaly_type,
            "severity": anomaly.severity,
            "score": anomaly.isolation_forest_score,
            "detected_at": str(anomaly.detected_at)
        }
        for anomaly in anomalies.order_by("-detected_at")[:50]
    ]

    return json.dumps(
        data,
        ensure_ascii=False,
        default=str
    )


def _calculate_fair_price(product, margin_percent=5.0):
    valid_products = ["OLIVE_OIL", "DATES", "CEREALS"]

    if product not in valid_products:
        return "Produit invalide."

    if not 0 <= margin_percent <= 100:
        return "La marge doit etre comprise entre 0 et 100 %."

    average = WarehouseLot.objects.filter(
        product=product
    ).aggregate(
        average_price=Avg("farm_gate_price")
    )["average_price"]

    if average is None:
        return "Aucune donnee de prix disponible pour ce produit."

    margin = Decimal(str(margin_percent))

    fair_price = average * (
        Decimal("1") + margin / Decimal("100")
    )

    result = {
        "product": product,
        "average_farm_gate_price": round(float(average), 3),
        "margin_percent": margin_percent,
        "indicative_fair_price": round(float(fair_price), 3),
        "currency": "TND/kg"
    }

    return json.dumps(
        result,
        ensure_ascii=False,
        default=str
    )


# ==========================================
# RESOURCE 1 : PRIX DES PRODUITS
# ==========================================

@mcp.resource("market://prices")
async def get_market_prices() -> str:
    """Consulter les prix moyens des produits agricoles."""

    return await sync_to_async(_get_market_prices)()


# ==========================================
# RESOURCE 2 : LOTS DES ENTREPOTS
# ==========================================

@mcp.resource("warehouse://lots")
async def get_warehouse_lots() -> str:
    """Consulter les lots disponibles dans les entrepots."""

    return await sync_to_async(_get_warehouse_lots)()


# ==========================================
# TOOL 1 : DETECTION DES ANOMALIES
# ==========================================

@mcp.tool()
async def detect_hoarding(product: str = "") -> str:
    """
    Consulter les anomalies de stockage et les hausses
    de prix deja enregistrees dans la base.
    """

    return await sync_to_async(_detect_hoarding)(product)


# ==========================================
# TOOL 2 : CALCUL DU PRIX EQUITABLE
# ==========================================

@mcp.tool()
async def calculate_fair_price(
    product: str,
    margin_percent: float = 5.0
) -> str:
    """
    Calculer un prix indicatif a partir du prix moyen
    paye aux producteurs et d'une marge choisie.
    """

    return await sync_to_async(_calculate_fair_price)(
        product,
        margin_percent
    )


# ==========================================
# DEMARRAGE DU SERVEUR MCP
# ==========================================

if __name__ == "__main__":
    mcp.run()
