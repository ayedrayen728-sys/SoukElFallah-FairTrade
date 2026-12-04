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

    # 1. Speculative Hoarding Detector

    def test_detects_speculation_when_all_conditions_are_met(self):
        skill = SpeculativeHoardingDetectorSkill()

        result = skill.execute(
            current_price=13,
            previous_price=10,
            retention_days=60,
            shortage_detected=True,
        )

        self.assertTrue(result["detected"])

    def test_no_speculation_without_shortage(self):
        skill = SpeculativeHoardingDetectorSkill()

        result = skill.execute(
            current_price=13,
            previous_price=10,
            retention_days=60,
            shortage_detected=False,
        )

        self.assertFalse(result["detected"])

    def test_no_speculation_when_retention_is_not_over_45_days(self):
        skill = SpeculativeHoardingDetectorSkill()

        result = skill.execute(
            current_price=13,
            previous_price=10,
            retention_days=45,
            shortage_detected=True,
        )

        self.assertFalse(result["detected"])

    def test_no_speculation_when_price_increase_is_not_over_25_percent(self):
        skill = SpeculativeHoardingDetectorSkill()

        result = skill.execute(
            current_price=12.5,
            previous_price=10,
            retention_days=60,
            shortage_detected=True,
        )

        self.assertFalse(result["detected"])

    # 2. Fair Margin Price Stabilizer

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

    # 3. ZK Origin and Quality Certifier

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