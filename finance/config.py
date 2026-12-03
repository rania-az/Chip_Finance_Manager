"""Παράμετροι εταιρείας και ελληνικής νομοθεσίας (έτος 2026).

Όλα τα ποσά είναι σε ευρώ (€). Οι κλάσεις είναι frozen, ώστε οι
παράμετροι να μην αλλάζουν κατά λάθος κατά την εκτέλεση.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class CompanyConfig:
    """Λειτουργικά δεδομένα της εικονικής εταιρείας μικροτσίπ."""

    company_name: str = "ChipForge Robotics Components Α.Ε. (εικονική)"

    # Ανθρώπινο δυναμικό
    employees: int = 20
    gross_monthly_salary: float = 1_500.00  # μικτός μηνιαίος μισθός ανά άτομο

    # Λειτουργικά έξοδα (μηνιαία)
    electricity: float = 500.00
    rent: float = 2_000.00
    water: float = 50.00

    # Παραγωγή
    pallets_per_month: int = 1
    pallet_cost: float = 4_000.00  # κόστος κατασκευής ανά παλέτα
    chips_per_pallet: int = 350
    chip_price: float = 500.00  # τιμή πώλησης ανά μικροτσίπ

    def __post_init__(self) -> None:
        if self.employees < 0:
            raise ValueError("Ο αριθμός εργαζομένων δεν μπορεί να είναι αρνητικός.")
        if self.pallets_per_month < 0:
            raise ValueError("Ο αριθμός παλετών δεν μπορεί να είναι αρνητικός.")
        for name in ("gross_monthly_salary", "electricity", "rent", "water",
                     "pallet_cost", "chip_price"):
            if getattr(self, name) < 0:
                raise ValueError(f"Το πεδίο '{name}' δεν μπορεί να είναι αρνητικό.")


# Κλίμακα φόρου εισοδήματος μισθωτών 2026: (εύρος κλιμακίου, συντελεστής)
INCOME_TAX_BRACKETS_2026: tuple[tuple[float, float], ...] = (
    (10_000, 0.09),
    (10_000, 0.20),
    (10_000, 0.26),
    (10_000, 0.34),
    (20_000, 0.39),
    (math.inf, 0.44),
)


@dataclass(frozen=True)
class GreekTaxRules:
    """Συντελεστές ελληνικής νομοθεσίας για το 2026.

    Πηγές: e-ΕΦΚΑ (εισφορές μισθωτών ιδιωτικού τομέα, χωρίς βαρέα/ανθυγιεινά),
    ΚΦΕ ν. 4172/2013 (φόρος νομικών προσώπων 22%), φορολογική μεταρρύθμιση 2026 (νέα κλίμακα μισθωτών).
    Επιβεβαιώστε με λογιστή πριν από πραγματική χρήση.
    """

    year: int = 2026

    # Ασφαλιστικές εισφορές e-ΕΦΚΑ επί των μικτών αποδοχών
    employer_efka_rate: float = 0.2179  # εργοδοτικές
    employee_efka_rate: float = 0.1337  # εργαζομένου (παρακρατούνται από τον μικτό)

    # 14 μισθοί/έτος: 12 + δώρο Χριστουγέννων (1) + δώρο Πάσχα (0,5) + επίδομα αδείας (0,5)
    salaries_per_year: float = 14.0

    # Φόρος εισοδήματος νομικών προσώπων (Α.Ε.)
    corporate_tax_rate: float = 0.22
    # Φόρος μερισμάτων (μόνο αν διανεμηθούν κέρδη στους μετόχους)
    dividend_tax_rate: float = 0.05

    # Φόρος μισθωτών (παρακράτηση, ενημερωτικά: δεν είναι κόστος της εταιρείας)
    income_tax_brackets: tuple[tuple[float, float], ...] = INCOME_TAX_BRACKETS_2026
    tax_reduction_no_children: float = 777.00  # μείωση φόρου (άγαμος, χωρίς τέκνα)
    tax_reduction_threshold: float = 12_000.00  # πάνω από αυτό η μείωση φθίνει
    tax_reduction_decrease_per_1000: float = 20.00

    # Ενδοκοινοτική παράδοση αγαθών προς Ιρλανδία (άρθρο 28 Κώδικα ΦΠΑ): 0% ΦΠΑ
    export_vat_rate: float = 0.0
