# Track 8 - Agent Skills

This folder documents the three modular Agent Skills implemented
for the SoukElFallah-FairTrade project.

## 1. SpeculativeHoardingDetectorSkill

Detects potential speculation during a shortage.

Required inputs:
- current_price
- previous_price
- retention_days
- shortage_detected

Detection rules:
- Price increase must be strictly greater than 25%.
- Product retention must be strictly greater than 45 days.
- A shortage must be detected.

All three conditions must be true to detect potential speculation.

## 2. FairMarginPriceStabilizerSkill

Analyzes agricultural prices and proposes a fair price.

Required inputs:
- producer_price
- wholesale_price

The skill calculates the margin and checks whether it exceeds
the configured maximum margin percentage.

## 3. ZKOriginAndQualityCertifierSkill

Validates agricultural lot origin and quality information.

Required inputs:
- lot_code
- product
- origin
- producer
- cooperative
- acidity
- humidity

Note: The current implementation validates the provided information.
It does not generate a real cryptographic Zero-Knowledge proof.

## Tests

Run the unit tests with:

```bash
python manage.py test core