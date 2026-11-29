
from django.test import SimpleTestCase

from core.skills.speculative_hoarding_detector import (
    SpeculativeHoardingDetectorSkill,
)
from core.skills.fair_margin_price_stabilizer import (
    FairMarginPriceStabilizerSkill,
)
from core.skills.zk_origin_quality_certifier import (
    ZKOriginAndQualityCertifierSkill,
)


class AgentSkillsTests(SimpleTestCase):

    def test_hoarding_detector_detects_anomaly(self):
        skill = SpeculativeHoardingDetectorSkill(
            price_spike_threshold=20,
            retention_days_threshold=45,
        )

        result = skill.execute(
            current_price=15,
            previous_price=10,
            retention_days=60,
        )

        self.assertTrue(result["detected"])
        self.assertEqual(len(result["anomalies"]), 2)

    def test_hoarding_detector_no_anomaly(self):
        skill = SpeculativeHoardingDetectorSkill(
            price_spike_threshold=20,
            retention_days_threshold=45,
        )

        result = skill.execute(
            current_price=11,
            previous_price=10,
            retention_days=20,
        )

        self.assertFalse(result["detected"])

    def test_fair_price_calculation(self):
        skill = FairMarginPriceStabilizerSkill(
            max_margin_percentage=20,
        )

        result = skill.execute(
            producer_price=10,
            wholesale_price=15,
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["fair_price"], 12)
        self.assertTrue(result["margin_exceeded"])

    def test_fair_price_invalid_input(self):
        skill = FairMarginPriceStabilizerSkill()

        result = skill.execute(
            producer_price=-10,
            wholesale_price=15,
        )

        self.assertFalse(result["success"])

    def test_zk_certifier_valid_data(self):
        skill = ZKOriginAndQualityCertifierSkill()

        result = skill.execute(
            lot_code="OLIVE-2026-001",
            product="OLIVE_OIL",
            origin="Sfax",
            producer="Producer 1",
            cooperative="Coop Sfax",
            acidity=0.8,
            humidity=12.5,
        )

        self.assertTrue(result["certified"])

    def test_zk_certifier_invalid_data(self):
        skill = ZKOriginAndQualityCertifierSkill()

        result = skill.execute(
            lot_code="OLIVE-2026-001",
            product="OLIVE_OIL",
            origin="Sfax",
            producer="Producer 1",
            cooperative="Coop Sfax",
            acidity=0.8,
            humidity=120,
        )

        self.assertFalse(result["certified"])
        self.assertTrue(len(result["errors"]) > 0)
