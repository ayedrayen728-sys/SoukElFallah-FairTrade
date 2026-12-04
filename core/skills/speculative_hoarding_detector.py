from typing import Any
from core.skills.base_skill import BaseSkill


class SpeculativeHoardingDetectorSkill(BaseSkill):
    name = "speculative_hoarding_detector"
    description = "Detects potential speculation during a shortage."

    def __init__(
        self,
        price_spike_threshold: float = 25.0,
        retention_days_threshold: int = 45,
    ):
        self.price_spike_threshold = price_spike_threshold
        self.retention_days_threshold = retention_days_threshold

    def execute(self, **kwargs: Any) -> dict[str, Any]:
        current_price = kwargs.get("current_price")
        previous_price = kwargs.get("previous_price")
        retention_days = kwargs.get("retention_days")
        shortage_detected = kwargs.get("shortage_detected", False)

        if current_price is None or previous_price is None:
            return {
                "skill": self.name,
                "detected": False,
                "message": "Current and previous prices are required.",
            }

        if previous_price <= 0:
            return {
                "skill": self.name,
                "detected": False,
                "message": "Previous price must be greater than zero.",
            }

        increase = (
            (current_price - previous_price) / previous_price
        ) * 100

        price_spike = increase > self.price_spike_threshold

        excessive_retention = (
            retention_days is not None
            and retention_days > self.retention_days_threshold
        )

        detected = (
            price_spike
            and excessive_retention
            and shortage_detected is True
        )

        return {
            "skill": self.name,
            "detected": detected,
            "price_increase_percentage": round(increase, 2),
            "retention_days": retention_days,
            "shortage_detected": shortage_detected,
            "conditions": {
                "price_spike": price_spike,
                "excessive_retention": excessive_retention,
                "shortage": shortage_detected,
            },
            "message": (
                "Potential speculation detected."
                if detected
                else "Speculation conditions not met."
            ),
        }