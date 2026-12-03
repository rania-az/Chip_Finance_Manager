import pytest

from finance import CompanyConfig, FinanceCalculator


@pytest.fixture
def calc() -> FinanceCalculator:
    return FinanceCalculator()


def test_revenue_from_production(calc):
    # 1 παλέτα × 350 τσίπ × 500 €
    assert calc.chips_produced() == 350
    assert calc.revenue() == 175_000.00


def test_revenue_scales_with_pallets():
    calc = FinanceCalculator(CompanyConfig(pallets_per_month=3))
    assert calc.revenue() == 525_000.00
    assert calc.report().production_cost == 12_000.00


def test_payroll_includes_14_salaries_and_employer_efka(calc):
    # 20 × 1.500 × 14 / 12 = 35.000 · ΕΦΚΑ 21,79% = 7.626,50
    assert calc.monthly_gross_salaries() == 35_000.00
    assert calc.monthly_employer_efka() == 7_626.50


def test_monthly_report_totals(calc):
    r = calc.report()
    assert r.total_expenses == 49_176.50
    assert r.profit_before_tax == 125_823.50
    assert r.corporate_tax == 27_681.17  # 22%
    assert r.net_profit == 98_142.33


def test_annual_report_is_twelve_months(calc):
    monthly, annual = calc.report(1), calc.report(12)
    assert annual.revenue == monthly.revenue * 12
    assert annual.net_profit == pytest.approx(monthly.net_profit * 12, abs=0.1)


def test_no_tax_on_loss():
    calc = FinanceCalculator(CompanyConfig(pallets_per_month=0))
    r = calc.report()
    assert r.profit_before_tax < 0
    assert r.corporate_tax == 0


@pytest.mark.parametrize("taxable, expected", [
    (0, 0.0),
    (8_000, 0.0),            # 720 φόρος - 777 μείωση -> 0
    (10_000, 123.00),        # 900 - 777
    (18_192.30, 1_885.31),   # μισθωτός με 1.500 € × 14
])
def test_income_tax_2026_scale(calc, taxable, expected):
    assert calc.income_tax(taxable) == expected


def test_employee_net_pay(calc):
    pay = calc.employee_net_pay()
    assert pay.annual_gross == 21_000.00
    assert pay.annual_employee_efka == 2_807.70
    assert pay.net_per_payment == 1_164.79


def test_break_even(calc):
    # σταθερά 45.176,50 € / (175.000 - 4.000) ανά παλέτα -> 1 παλέτα
    assert calc.monthly_fixed_costs() == 45_176.50
    assert calc.contribution_per_pallet() == 171_000.00
    assert calc.break_even_pallets() == 1


def test_break_even_with_cheap_chips():
    calc = FinanceCalculator(CompanyConfig(chip_price=20))  # 7.000 - 4.000 = 3.000/παλέτα
    assert calc.break_even_pallets() == 16  # ceil(45.176,5 / 3.000)


def test_no_break_even_when_each_pallet_loses_money():
    assert FinanceCalculator(CompanyConfig(chip_price=10)).break_even_pallets() is None


@pytest.mark.parametrize("field",["employees", "pallets_per_month", "rent", "chip_price"])
def test_negative_values_rejected(field):
    with pytest.raises(ValueError):
        CompanyConfig(**{field: -1})
