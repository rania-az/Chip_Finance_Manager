"""Μορφοποίηση ποσών με ελληνικά πρότυπα (1.234,56 €)."""
from __future__ import annotations


def eur(value: float, decimals: int = 2) -> str:
    text = f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{text} €"


def pct(value: float, decimals: int = 2) -> str:
    return f"{value * 100:.{decimals}f}".replace(".", ",") + "%"
