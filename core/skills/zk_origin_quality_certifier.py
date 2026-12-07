from typing import Any

from core.skills.base_skill import BaseSkill


class ZKOriginAndQualityCertifierSkill(BaseSkill):
    """
    Verifies the origin and quality information of an agricultural lot.
    Prepares the data required for a future Zero-Knowledge certification.
    """

    name = "zk_origin_quality_certifier"
    description = "Verifies agricultural lot origin and quality information."

    def execute(self, **kwargs: Any) -> dict[str, Any]:
        lot_code = kwargs.get("lot_code")
        product = kwargs.get("product")
        origin = kwargs.get("origin")
        producer = kwargs.get("producer")
        cooperative = kwargs.get("cooperative")
        acidity = kwargs.get("acidity")
        humidity = kwargs.get("humidity")

        errors = []

        if not lot_code:
            errors.append("Lot code is required.")

        if not product:
            errors.append("Product type is required.")

        if not origin:
            errors.append("Origin is required.")

        if not producer:
            errors.append("Producer information is required.")

        if not cooperative:
            errors.append("Cooperative information is required.")

        if acidity is None or acidity < 0:
            errors.append("A valid acidity value is required.")

        if humidity is None or not 0 <= humidity <= 100:
            errors.append("Humidity must be between 0 and 100.")

        if errors:
            return {
                "skill": self.name,
                "certified": False,
                "errors": errors,
            }

        certification_data = {
            "lot_code": lot_code,
            "product": product,
            "origin": origin,
            "producer": producer,
            "cooperative": cooperative,
            "acidity": acidity,
            "humidity": humidity,
        }

        return {
            "skill": self.name,
            "certified": True,
            "message": "Origin and quality information verified.",
            "certification_data": certification_data,
        }