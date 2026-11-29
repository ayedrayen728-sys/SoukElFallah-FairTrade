# SoukElFallah - Agent Skills

## 1. SpeculativeHoardingDetectorSkill
Detects suspicious wholesale price increases and excessive lot retention.

Inputs:
- current_price
- previous_price
- retention_days

## 2. FairMarginPriceStabilizerSkill
Calculates the wholesale margin and proposes a price based on a configurable maximum margin.

Inputs:
- producer_price
- wholesale_price

## 3. ZKOriginAndQualityCertifierSkill
Checks that the agricultural lot contains the required origin and quality information.

Inputs:
- lot_code
- product
- origin
- producer
- cooperative
- acidity
- humidity

Note: The current implementation validates provided information. It does not generate a real cryptographic Zero-Knowledge proof.

## Tests
Run the unit tests with:

```powershell
python manage.py test core
