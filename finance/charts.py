"""Γράφημα κατανομής εξόδων και κερδοφορίας (PNG με matplotlib)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # χωρίς παράθυρο: απλή αποθήκευση σε αρχείο
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from .calculator import FinancialReport  # noqa: E402

SERIES = "#257de0"        # μπλε: ποσά (μέγεθος)
ACCENT = "#0e3d7e"        # σκούρο μπλε: καθαρό κέρδος
TEXT = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e6e6e6"


def _euro(value: float, _pos: object = None) -> str:
    return f"{value:,.0f} €".replace(",", ".")


def _style(ax: plt.Axes, title: str) -> None:
    ax.set_title(title, loc="left", fontsize=12, color=TEXT, pad=10, fontweight="bold")
    ax.xaxis.set_major_formatter(FuncFormatter(_euro))
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=TEXT_SECONDARY, length=0, labelsize=9)
    ax.tick_params(axis="y", colors=TEXT, labelsize=10)


def _bars(ax: plt.Axes, labels: list[str], values: list[float], colors: list[str]) -> None:
    y = range(len(labels))
    ax.barh(list(y), values, color=colors, height=0.6, edgecolor="white", linewidth=2)
    ax.set_yticks(list(y), labels)
    ax.invert_yaxis()
    peak = max(values) if values else 0
    for i, v in enumerate(values):
        ax.text(v + peak * 0.01, i, _euro(v), va="center", fontsize=9, color=TEXT)
    ax.set_xlim(0, peak * 1.22 if peak else 1)


def save_report_chart(report: FinancialReport, output: Path) -> Path:
    """Αποθηκεύει δύο οριζόντια ραβδογράμματα σε ένα PNG."""
    output.parent.mkdir(parents=True, exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8.5), dpi=150,
                                   gridspec_kw={"height_ratios": [6, 4]})

    expenses = [
        ("Μικτοί μισθοί (14 μισθοί)", report.gross_salaries),
        ("Εργοδοτικές εισφορές ΕΦΚΑ", report.employer_efka),
        ("Κόστος παραγωγής (παλέτες)", report.production_cost),
        ("Ενοίκιο", report.rent),
        ("Ρεύμα", report.electricity),
        ("Νερό", report.water),
    ]
    expenses.sort(key=lambda item: item[1], reverse=True)
    _bars(ax1, [e[0] for e in expenses], [e[1] for e in expenses],
          [SERIES] * len(expenses))
    _style(ax1, f"Έξοδα ανά κατηγορία ({report.period.lower()})")

    summary = [
        ("Έσοδα", report.revenue),
        ("Σύνολο εξόδων", report.total_expenses),
        ("Φόρος εισοδήματος (22%)", report.corporate_tax),
        ("Καθαρό κέρδος", max(report.net_profit, 0.0)),
    ]
    _bars(ax2, [s[0] for s in summary], [s[1] for s in summary],
          [SERIES, SERIES, SERIES, ACCENT])
    _style(ax2, "Από τα έσοδα στο καθαρό κέρδος")

    fig.text(0.01, 0.005,
             "Εικονικά δεδομένα. Συντελεστές 2026: ΕΦΚΑ εργοδότη 21,79%, φόρος Α.Ε. 22%.",
             fontsize=8, color=TEXT_SECONDARY)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(output, facecolor="white")
    plt.close(fig)
    return output
