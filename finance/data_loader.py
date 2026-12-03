"""Ανάγνωση τιμολογίων και στοιχείων πελατών, ΜΟΝΟ για ανάγνωση.

Το module σκόπιμα δεν παρέχει καμία συνάρτηση εγγραφής. Πριν από κάθε
ανάγνωση γίνεται έλεγχος ακεραιότητας (SHA-256).
"""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from .integrity import verify_integrity
from .models import Customer, Invoice

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "protected"


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:  # mode "r": read-only
        return list(csv.DictReader(fh))


class ReadOnlyRepository:
    """Αποθήκη δεδομένων μόνο για ανάγνωση.

    Επιστρέφει tuples και MappingProxyType (αμετάβλητες δομές), ώστε ούτε
    ο κώδικας που τα χρησιμοποιεί να μπορεί να τα αλλάξει.
    """

    def __init__(self, data_dir: Path = DEFAULT_DATA_DIR, verify: bool = True) -> None:
        self.data_dir = Path(data_dir)
        if verify:
            verify_integrity(self.data_dir)
        self._customers = MappingProxyType({
            row["customer_id"]: Customer(**row)
            for row in _read_rows(self.data_dir / "customers.csv")
        })
        self._invoices = tuple(
            Invoice(
                invoice_no=row["invoice_no"],
                issue_date=date.fromisoformat(row["issue_date"]),
                customer_id=row["customer_id"],
                pallets=int(row["pallets"]),
                chips=int(row["chips"]),
                unit_price=float(row["unit_price"]),
                net_amount=float(row["net_amount"]),
                vat_rate=float(row["vat_rate"]),
                vat_amount=float(row["vat_amount"]),
                total_amount=float(row["total_amount"]),
            )
            for row in _read_rows(self.data_dir / "invoices.csv")
        )

    @property
    def customers(self) -> Mapping[str, Customer]:
        return self._customers

    @property
    def invoices(self) -> tuple[Invoice, ...]:
        return self._invoices

    def invoiced_revenue(self, year: int | None = None) -> float:
        """Καθαρά έσοδα από τιμολόγια (χωρίς ΦΠΑ)."""
        return round(sum(i.net_amount for i in self._invoices
                         if year is None or i.issue_date.year == year), 2)
