"""Chip Finance Manager: γραμμή εντολών.

Παραδείγματα:
    python main.py                 # μηνιαία αναφορά (1 παλέτα/μήνα)
    python main.py --pallets 3     # 3 παλέτες τον μήνα
    python main.py --months 12     # ετήσια αναφορά
    python main.py --chart         # αποθήκευση γραφήματος στο reports/
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
except ModuleNotFoundError:
    sys.exit("Δεν βρέθηκαν οι βιβλιοθήκες. Τρέξτε την εφαρμογή μέσα από το virtual environment:\n"
             "  .venv\\Scripts\\activate      (cmd)  ή  .venv\\Scripts\\Activate.ps1 (PowerShell)\n"
             "  python main.py\n"
             "ή απευθείας:  .venv\\Scripts\\python.exe main.py")

from finance import CompanyConfig, FinanceCalculator, FinancialReport
from finance.data_loader import ReadOnlyRepository
from finance.integrity import IntegrityError

from finance.formatting import eur

# Οι κονσόλες των Windows με ελληνική κωδικοσελίδα (cp1253) δεν έχουν σύμβολα όπως το ✔.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

console = Console()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Έσοδα/έξοδα εικονικής εταιρείας μικροτσίπ")
    p.add_argument("--pallets", type=int, default=CompanyConfig.pallets_per_month,
                   help="παλέτες παραγωγής ανά μήνα (προεπιλογή: 1)")
    p.add_argument("--months", type=int, default=1,
                   help="διάρκεια περιόδου σε μήνες (1 = μηνιαία, 12 = ετήσια)")
    p.add_argument("--chart", action="store_true",
                   help="αποθήκευση γραφήματος PNG στον φάκελο reports/")
    return p.parse_args(argv)


def render_report(report: FinancialReport, calc: FinanceCalculator) -> None:
    c, r = calc.company, calc.rules

    income = Table(title="Έσοδα από παραγωγή", title_justify="left", show_header=True)
    income.add_column("Στοιχείο")
    income.add_column("Τιμή", justify="right")
    income.add_row("Παλέτες", f"{report.pallets}")
    income.add_row("Μικροτσίπ ανά παλέτα", f"{c.chips_per_pallet}")
    income.add_row("Μικροτσίπ συνολικά", f"{report.chips_produced:,}".replace(",", "."))
    income.add_row("Τιμή πώλησης / τσίπ", eur(c.chip_price))
    income.add_row("[bold]Έσοδα[/bold]", f"[bold]{eur(report.revenue)}[/bold]")

    costs = Table(title="Έξοδα", title_justify="left")
    costs.add_column("Κατηγορία")
    costs.add_column("Ποσό", justify="right")
    costs.add_row(f"Μικτοί μισθοί ({c.employees} × {eur(c.gross_monthly_salary)}, "
                  f"πρόβλεψη {r.salaries_per_year:g} μισθών)", eur(report.gross_salaries))
    costs.add_row(f"Εργοδοτικές εισφορές ΕΦΚΑ ({r.employer_efka_rate:.2%})",
                  eur(report.employer_efka))
    costs.add_row(f"Κόστος παραγωγής ({report.pallets} × {eur(c.pallet_cost)})",
                  eur(report.production_cost))
    costs.add_row("Ενοίκιο", eur(report.rent))
    costs.add_row("Ρεύμα", eur(report.electricity))
    costs.add_row("Νερό", eur(report.water))
    costs.add_row("[bold]Σύνολο εξόδων[/bold]", f"[bold]{eur(report.total_expenses)}[/bold]")

    result = Table(title="Αποτελέσματα", title_justify="left")
    result.add_column("Μέγεθος")
    result.add_column("Ποσό", justify="right")
    result.add_row("Κέρδος προ φόρων", eur(report.profit_before_tax))
    result.add_row(f"Φόρος εισοδήματος Α.Ε. ({r.corporate_tax_rate:.0%})",
                   eur(report.corporate_tax))
    style = "green" if report.net_profit >= 0 else "red"
    result.add_row("[bold]Καθαρό κέρδος[/bold]",
                   f"[bold {style}]{eur(report.net_profit)}[/bold {style}]")
    result.add_row("Καθαρό περιθώριο", f"{report.net_margin:.1%}")
    if report.net_profit > 0:
        dividend_tax = report.net_profit * r.dividend_tax_rate
        result.add_row(f"[dim]Αν διανεμηθεί όλο: φόρος μερισμάτων "
                       f"{r.dividend_tax_rate:.0%}[/dim]", f"[dim]{eur(dividend_tax)}[/dim]")

    pay = calc.employee_net_pay()
    staff = Table(title="Ανά εργαζόμενο (ετήσια, ενημερωτικά)", title_justify="left")
    staff.add_column("Στοιχείο")
    staff.add_column("Ποσό", justify="right")
    staff.add_row("Μικτές αποδοχές έτους", eur(pay.annual_gross))
    staff.add_row(f"Εισφορές εργαζομένου ({r.employee_efka_rate:.2%})",
                  eur(pay.annual_employee_efka))
    staff.add_row("Φόρος μισθωτών (κλίμακα 2026, χωρίς τέκνα)", eur(pay.annual_income_tax))
    staff.add_row("Καθαρές αποδοχές έτους", eur(pay.annual_net))
    staff.add_row(f"Καθαρά ανά μισθό ({r.salaries_per_year:g} καταβολές)",
                  eur(pay.net_per_payment))

    console.print(Panel.fit(f"[bold]{c.company_name}[/bold]\n"
                            f"Περίοδος: {report.period} · Νομοθεσία {r.year}",
                            border_style="blue"))
    for table in (income, costs, result, staff):
        console.print(table)
    console.print("[dim]Πωλήσεις προς Ιρλανδία: ενδοκοινοτική παράδοση, ΦΠΑ 0% "
                  "(άρθρο 28 Κώδικα ΦΠΑ).[/dim]")


def render_invoices(repo: ReadOnlyRepository) -> None:
    for customer in repo.customers.values():
        console.print(f"Πελάτης: [bold]{customer.name}[/bold] · {customer.city}, "
                      f"{customer.country} · ΑΦΜ/VAT {customer.vat_number}")
    table = Table(title="Τιμολόγια (μόνο για ανάγνωση)", title_justify="left")
    for col in ("Αρ.", "Ημερομηνία", "Πελάτης", "Τσίπ", "Καθαρό", "ΦΠΑ", "Σύνολο"):
        table.add_column(col, no_wrap=True,
                         justify="right" if col in {"Τσίπ", "Καθαρό", "ΦΠΑ", "Σύνολο"}
                         else "left")
    for inv in repo.invoices:
        table.add_row(inv.invoice_no, inv.issue_date.strftime("%d/%m/%Y"),
                      inv.customer_id, str(inv.chips), eur(inv.net_amount),
                      eur(inv.vat_amount), eur(inv.total_amount))
    console.print(table)
    console.print(f"Σύνολο τιμολογημένων εσόδων: [bold]{eur(repo.invoiced_revenue())}[/bold]")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        company = replace(CompanyConfig(), pallets_per_month=args.pallets)
        calc = FinanceCalculator(company)
        report = calc.report(months=args.months)
    except ValueError as exc:
        console.print(f"[red]Σφάλμα: {exc}[/red]")
        return 2

    try:
        repo = ReadOnlyRepository()
    except (IntegrityError, FileNotFoundError) as exc:
        console.print(f"[bold red]ΠΡΟΣΟΧΗ: {exc}[/bold red]")
        console.print("Τα προστατευμένα δεδομένα δεν φορτώθηκαν.")
        return 1

    console.print("[green]✔ Έλεγχος ακεραιότητας δεδομένων: OK[/green]")
    render_report(report, calc)
    render_invoices(repo)

    if args.chart:
        from finance.charts import save_report_chart
        out = Path(__file__).resolve().parent / "reports" / f"report_{args.months}m.png"
        console.print(f"Γράφημα: {save_report_chart(report, out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
