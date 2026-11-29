
from typing import Any

from core.skills.base_skill import BaseSkill


class SpeculativeHoardingDetectorSkill(BaseSkill):
    """
    Detects excessive stock retention and abnormal wholesale price increases.
    """

    name = "speculative_hoarding_detector"
    description = "Detects hoarding and wholesale price spikes."

    def __init__(
        self,
        price_spike_threshold: float = 20.0,
        retention_days_threshold: int | None = None,
    ):
        self.price_spike_threshold = price_spike_threshold
        self.retention_days_threshold = retention_days_threshold

    def execute(self, **kwargs: Any) -> dict[str, Any]:
        current_price = kwargs.get("current_price")
        previous_price = kwargs.get("previous_price")
        retention_days = kwargs.get("retention_days")

        anomalies = []

        # Detect abnormal wholesale price increase
        if current_price is not None and previous_price is not None:
            if previous_price > 0:
                increase = (
                    (current_price - previous_price)
                    / previous_price
                ) * 100

                if increase >= self.price_spike_threshold:
                    anomalies.append({
                        "type": "PRICE_SPIKE",
                        "severity": "CRITICAL",
                        "increase_percentage": round(increase, 2),
                    })

        # Detect excessive stock retention
        if (
            retention_days is not None
            and self.retention_days_threshold is not None
        ):
            if retention_days > self.retention_days_threshold:
                anomalies.append({
                    "type": "HOARDING",
                    "severity": "CRITICAL",
                    "retention_days": retention_days,
                })

        return {
            "skill": self.name,
            "detected": len(anomalies) > 0,
            "anomalies": anomalies,
        }