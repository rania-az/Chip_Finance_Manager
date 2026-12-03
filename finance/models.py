"""Αμετάβλητα (frozen) μοντέλα για τα προστατευμένα δεδομένα.

Τα αντικείμενα αυτά δεν μπορούν να τροποποιηθούν μετά τη δημιουργία τους:
οποιαδήποτε απόπειρα αλλαγής πεδίου προκαλεί FrozenInstanceError.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Customer:
    customer_id: str
    name: str
    country: str
    city: str
    vat_number: str
    email: str


@dataclass(frozen=True)
class Invoice:
    invoice_no: str
    issue_date: date
    customer_id: str
    pallets: int
    chips: int
    unit_price: float
    net_amount: float
    vat_rate: float
    vat_amount: float
    total_amount: float
