
from typing import Any

from core.skills.base_skill import BaseSkill


class FairMarginPriceStabilizerSkill(BaseSkill):
    """
    Calculates a fair agricultural price based on producer price
    and wholesale price.
    """

    name = "fair_margin_price_stabilizer"
    description = "Analyzes agricultural prices and proposes fair prices."

    def __init__(self, max_margin_percentage: float = 20.0):
        self.max_margin_percentage = max_margin_percentage

    def execute(self, **kwargs: Any) -> dict[str, Any]:
        producer_price = kwargs.get("producer_price")
        wholesale_price = kwargs.get("wholesale_price")

        if producer_price is None or wholesale_price is None:
            return {
                "skill": self.name,
                "success": False,
                "message": "Producer price and wholesale price are required.",
            }

        if producer_price <= 0 or wholesale_price <= 0:
            return {
                "skill": self.name,
                "success": False,
                "message": "Prices must be greater than zero.",
            }

        margin = wholesale_price - producer_price
        margin_percentage = (margin / producer_price) * 100

        fair_price = producer_price * (
            1 + self.max_margin_percentage / 100
        )

        return {
            "skill": self.name,
            "success": True,
            "producer_price": round(producer_price, 2),
            "wholesale_price": round(wholesale_price, 2),
            "margin": round(margin, 2),
            "margin_percentage": round(margin_percentage, 2),
            "max_margin_percentage": self.max_margin_percentage,
            "fair_price": round(fair_price, 2),
            "margin_exceeded": margin_percentage > self.max_margin_percentage,
        }