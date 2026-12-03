"""Υπολογισμός εσόδων, εξόδων, φόρων και κέρδους."""
from __future__ import annotations

import math
from dataclasses import dataclass

from .config import CompanyConfig, GreekTaxRules


def _r(value: float) -> float:
    """Στρογγυλοποίηση σε λεπτά του ευρώ."""
    return round(value + 0.0, 2)


@dataclass(frozen=True)
class EmployeeNetPay:
    """Ανάλυση μισθοδοσίας ενός εργαζομένου (ετήσια και ανά καταβολή)."""

    annual_gross: float
    annual_employee_efka: float
    annual_taxable: float
    annual_income_tax: float
    annual_net: float
    net_per_payment: float  # καθαρά ανά μισθό (14 καταβολές)


@dataclass(frozen=True)
class FinancialReport:
    """Οικονομική εικόνα για μια περίοδο (μήνα ή έτος)."""

    period: str
    months: int

    # Παραγωγή και έσοδα
    pallets: int
    chips_produced: int
    revenue: float

    # Έξοδα
    gross_salaries: float  # περιλαμβάνει πρόβλεψη δώρων και επιδόματος αδείας
    employer_efka: float
    electricity: float
    rent: float
    water: float
    production_cost: float

    # Φόροι
    corporate_tax: float

    @property
    def payroll_cost(self) -> float:
        return _r(self.gross_salaries + self.employer_efka)

    @property
    def operating_costs(self) -> float:
        return _r(self.electricity + self.rent + self.water)

    @property
    def total_expenses(self) -> float:
        """Σύνολο εξόδων πριν από τον φόρο εισοδήματος."""
        return _r(self.payroll_cost + self.operating_costs + self.production_cost)

    @property
    def profit_before_tax(self) -> float:
        return _r(self.revenue - self.total_expenses)

    @property
    def net_profit(self) -> float:
        return _r(self.profit_before_tax - self.corporate_tax)

    @property
    def net_margin(self) -> float:
        return self.net_profit / self.revenue if self.revenue else 0.0


class FinanceCalculator:
    """Συγκεντρώνει όλη τη λογική υπολογισμών."""

    def __init__(self, company: CompanyConfig | None = None,
                 rules: GreekTaxRules | None = None) -> None:
        self.company = company or CompanyConfig()
        self.rules = rules or GreekTaxRules()

    # ---- Έσοδα -------------------------------------------------------------
    def chips_produced(self, months: int = 1) -> int:
        c = self.company
        return c.pallets_per_month * c.chips_per_pallet * months

    def revenue(self, months: int = 1) -> float:
        return _r(self.chips_produced(months) * self.company.chip_price)

    # ---- Μισθοδοσία ------------------------------------------------------
    def monthly_gross_salaries(self) -> float:
        """Μικτές αποδοχές όλων ανά μήνα, με πρόβλεψη 14 μισθών (14/12)."""
        c, r = self.company, self.rules
        return _r(c.employees * c.gross_monthly_salary * r.salaries_per_year / 12)

    def monthly_employer_efka(self) -> float:
        return _r(self.monthly_gross_salaries() * self.rules.employer_efka_rate)

    def income_tax(self, annual_taxable: float) -> float:
        """Φόρος εισοδήματος μισθωτού με την κλίμακα 2026 και τη μείωση φόρου."""
        r = self.rules
        tax, remaining = 0.0, max(annual_taxable, 0.0)
        for width, rate in r.income_tax_brackets:
            portion = min(remaining, width)
            tax += portion * rate
            remaining -= portion
            if remaining <= 0:
                break

        reduction = r.tax_reduction_no_children
        if annual_taxable > r.tax_reduction_threshold:
            excess = annual_taxable - r.tax_reduction_threshold
            reduction -= excess / 1000 * r.tax_reduction_decrease_per_1000
        return _r(max(tax - max(reduction, 0.0), 0.0))

    def employee_net_pay(self) -> EmployeeNetPay:
        c, r = self.company, self.rules
        annual_gross = _r(c.gross_monthly_salary * r.salaries_per_year)
        efka = _r(annual_gross * r.employee_efka_rate)
        taxable = _r(annual_gross - efka)
        tax = self.income_tax(taxable)
        net = _r(taxable - tax)
        return EmployeeNetPay(annual_gross, efka, taxable, tax, net,
                              _r(net / r.salaries_per_year))

    # ---- Νεκρό σημείο ------------------------------------------------------
    def monthly_fixed_costs(self) -> float:
        """Έξοδα που δεν εξαρτώνται από την παραγωγή (μισθοδοσία + λειτουργικά)."""
        c = self.company
        return _r(self.monthly_gross_salaries() + self.monthly_employer_efka()
                  + c.electricity + c.rent + c.water)

    def contribution_per_pallet(self) -> float:
        """Έσοδο ανά παλέτα μείον το κόστος κατασκευής της."""
        c = self.company
        return _r(c.chips_per_pallet * c.chip_price - c.pallet_cost)

    def break_even_pallets(self) -> int | None:
        """Ελάχιστες ολόκληρες παλέτες/μήνα για μη αρνητικό κέρδος προ φόρων.

        Επιστρέφει None αν κάθε παλέτα έχει ζημιά (δεν υπάρχει νεκρό σημείο).
        """
        margin = self.contribution_per_pallet()
        if margin <= 0:
            return None
        return math.ceil(self.monthly_fixed_costs() / margin)

    # ---- Αναφορές --------------------------------------------------------
    def report(self, months: int = 1) -> FinancialReport:
        """Αναφορά για `months` μήνες (1 = μηνιαία, 12 = ετήσια)."""
        if months < 1:
            raise ValueError("Η περίοδος πρέπει να είναι τουλάχιστον 1 μήνας.")
        c = self.company
        revenue = self.revenue(months)
        gross = _r(self.monthly_gross_salaries() * months)
        employer_efka = _r(self.monthly_employer_efka() * months)
        electricity = _r(c.electricity * months)
        rent = _r(c.rent * months)
        water = _r(c.water * months)
        production = _r(c.pallets_per_month * c.pallet_cost * months)

        expenses = gross + employer_efka + electricity + rent + water + production
        profit_before_tax = revenue - expenses
        corporate_tax = _r(max(profit_before_tax, 0.0) * self.rules.corporate_tax_rate)

        return FinancialReport(
            period="Μηνιαία" if months == 1 else f"{months} μήνες",
            months=months,
            pallets=c.pallets_per_month * months,
            chips_produced=self.chips_produced(months),
            revenue=revenue,
            gross_salaries=gross,
            employer_efka=employer_efka,
            electricity=electricity,
            rent=rent,
            water=water,
            production_cost=production,
            corporate_tax=corporate_tax,
        )
