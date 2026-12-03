"""Chip Finance Manager: γραφική διεπαφή (Streamlit).

Εκτέλεση:
    .venv\\Scripts\\python.exe -m streamlit run app.py
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from finance import CompanyConfig, FinanceCalculator, GreekTaxRules
from finance.data_loader import ReadOnlyRepository
from finance.formatting import eur, pct
from finance.integrity import IntegrityError

# ---- Παλέτα χρωμάτων (επικυρωμένη για αχρωματοψία) ------------------------
BLUE, BLUE_DARK, ORANGE, AQUA, YELLOW = "#257de0", "#0e3d7e", "#f47230", "#00b894", "#f2a600"
TEXT, GRID = "#191919", "#e6e6e6"

PLOT_CONFIG = {"displayModeBar": False, "locale": "el"}

GREEK_MONTHS = ["Ιαν", "Φεβ", "Μαρ", "Απρ", "Μάι", "Ιούν",
                "Ιούλ", "Αύγ", "Σεπ", "Οκτ", "Νοέ", "Δεκ"]

DEFAULTS = CompanyConfig()
RULES = GreekTaxRules()
DEFAULT_INPUTS = {
    "pallets": DEFAULTS.pallets_per_month,
    "chip_price": DEFAULTS.chip_price,
    "pallet_cost": DEFAULTS.pallet_cost,
    "chips_per_pallet": DEFAULTS.chips_per_pallet,
    "employees": DEFAULTS.employees,
    "salary": DEFAULTS.gross_monthly_salary,
    "rent": DEFAULTS.rent,
    "electricity": DEFAULTS.electricity,
    "water": DEFAULTS.water,
}

st.set_page_config(page_title="Chip Finance Manager", page_icon="🔌", layout="wide")

st.markdown(
    """
    <style>
      .block-container {padding-top: 3.2rem; padding-bottom: 3rem;}
      .hero {
        background: linear-gradient(120deg, #0e3d7e 0%, #257de0 100%);
        color: #fff; border-radius: 16px; padding: 1.4rem 1.8rem; margin-bottom: 1.2rem;
      }
      .hero h1 {color: #fff; font-size: 1.9rem; margin: 0 0 .25rem 0; padding: 0;}
      .hero p {color: #dbe9fb; margin: 0; font-size: .98rem;}
      .badge {display: inline-block; padding: .2rem .65rem; border-radius: 999px;
              font-size: .8rem; font-weight: 600; margin-top: .7rem; margin-right: .4rem;
              background: rgba(255,255,255,.16); color: #fff;}
      [data-testid="stMetricValue"] {font-size: clamp(0.95rem, 1.7vw, 1.55rem);}
      [data-testid="stMetricValue"] > div {overflow: visible; text-overflow: clip;}
      [data-testid="stMetricLabel"] p {white-space: normal; word-break: normal; overflow-wrap: normal; line-height: 1.25;}
      .stTabs [data-baseweb="tab"] {font-size: 1rem; padding: .5rem 1rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---- Βοηθητικά -------------------------------------------------------------
def style_fig(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        height=height, template="plotly_white", separators=",.",
        margin=dict(l=10, r=20, t=30, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT, size=13),
        hoverlabel=dict(bgcolor="white", font_size=13, font_color=TEXT),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID)
    return fig


def reset_inputs() -> None:
    for key, value in DEFAULT_INPUTS.items():
        st.session_state[key] = value


def load_repository() -> tuple[ReadOnlyRepository | None, str | None]:
    """Φορτώνει τα δεδομένα σε κάθε εκτέλεση, ώστε ο έλεγχος SHA-256 να είναι πάντα φρέσκος."""
    try:
        return ReadOnlyRepository(), None
    except (IntegrityError, FileNotFoundError) as exc:
        return None, str(exc)


def delta(current: float, baseline: float) -> str | None:
    diff = current - baseline
    if abs(diff) < 0.005:
        return None
    return ("+" if diff > 0 else "-") + eur(abs(diff), 0)


# ---- Πλαϊνή μπάρα: παράμετροι --------------------------------------------
with st.sidebar:
    st.header("⚙️ Παράμετροι")
    period = st.segmented_control("Περίοδος", ["Μήνας", "Έτος"], default="Μήνας") or "Μήνας"
    months = 12 if period == "Έτος" else 1

    # Οι αρχικές τιμές μπαίνουν μία φορά στο session_state· τα widgets διαβάζουν από εκεί,
    # ώστε η «Επαναφορά» να ενημερώνει και τους υπολογισμούς και τα πεδία.
    for _key, _value in DEFAULT_INPUTS.items():
        st.session_state.setdefault(_key, _value)

    with st.expander("🏭 Παραγωγή & πωλήσεις", expanded=True):
        pallets = st.slider("Παλέτες ανά μήνα", 0, 20, key="pallets")
        chip_price = st.number_input("Τιμή πώλησης / μικροτσίπ (€)", 0.0, 10_000.0,
                                     step=10.0, key="chip_price")
        pallet_cost = st.number_input("Κόστος κατασκευής / παλέτα (€)", 0.0, 1_000_000.0,
                                      step=100.0, key="pallet_cost")
        chips_per_pallet = st.number_input("Μικροτσίπ ανά παλέτα", 1, 10_000,
                                           step=10, key="chips_per_pallet")

    with st.expander("👥 Προσωπικό", expanded=True):
        employees = st.slider("Εργαζόμενοι", 0, 100, key="employees")
        salary = st.number_input("Μικτός μηνιαίος μισθός (€)", 0.0, 20_000.0,
                                 step=50.0, key="salary")

    with st.expander("🏢 Λειτουργικά έξοδα (μηνιαία)"):
        rent = st.number_input("Ενοίκιο (€)", 0.0, 100_000.0, step=100.0, key="rent")
        electricity = st.number_input("Ρεύμα (€)", 0.0, 100_000.0, step=50.0, key="electricity")
        water = st.number_input("Νερό (€)", 0.0, 10_000.0, step=10.0, key="water")

    st.button("↺ Επαναφορά αρχικών τιμών", on_click=reset_inputs, width="stretch")
    st.caption("Οι αλλαγές εδώ είναι σενάρια «τι θα γινόταν αν». "
               "Τα τιμολόγια και τα στοιχεία πελάτη δεν τροποποιούνται ποτέ.")

company = CompanyConfig(
    pallets_per_month=pallets, chip_price=chip_price, pallet_cost=pallet_cost,
    chips_per_pallet=int(chips_per_pallet), employees=employees,
    gross_monthly_salary=salary, rent=rent, electricity=electricity, water=water,
)
calc = FinanceCalculator(company, RULES)
report = calc.report(months)
base = FinanceCalculator(DEFAULTS, RULES).report(months)
repo, integrity_error = load_repository()

# ---- Κεφαλίδα --------------------------------------------------------------
integrity_badge = ("🔒 Δεδομένα: ακεραιότητα OK" if repo
                   else "⚠️ Δεδομένα: αποτυχία ελέγχου")
st.markdown(
    f"""
    <div class="hero">
      <h1>🔌 Chip Finance Manager</h1>
      <p>{DEFAULTS.company_name} · Μικροτσίπ ρομποτικής για κατασκευαστή ρομπότ στην Ιρλανδία</p>
      <span class="badge">📅 {period}</span>
      <span class="badge">⚖️ Ελληνική νομοθεσία {RULES.year}</span>
      <span class="badge">{integrity_badge}</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- KPI -------------------------------------------------------------------
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Έσοδα", eur(report.revenue, 0), delta(report.revenue, base.revenue), border=True)
k2.metric("Έξοδα", eur(report.total_expenses, 0),
          delta(report.total_expenses, base.total_expenses), delta_color="inverse", border=True)
k3.metric("Φόρος 22%", eur(report.corporate_tax, 0),
          delta(report.corporate_tax, base.corporate_tax), delta_color="off", border=True)
k4.metric("Καθαρό κέρδος", eur(report.net_profit, 0),
          delta(report.net_profit, base.net_profit), border=True)
k5.metric("Περιθώριο", pct(report.net_margin, 1), border=True,
          help="Καθαρό περιθώριο: καθαρό κέρδος ως ποσοστό των εσόδων.")

if report.net_profit < 0:
    st.error("Με αυτές τις παραμέτρους η εταιρεία έχει **ζημιά**: τα έξοδα ξεπερνούν "
             "τα έσοδα από την παραγωγή.", icon="📉")

tab_overview, tab_payroll, tab_inv, tab_law = st.tabs(
    ["📊 Επισκόπηση", "👥 Μισθοδοσία", "🧾 Τιμολόγια", "⚖️ Νομοθεσία"])

# ---- Επισκόπηση ------------------------------------------------------------
with tab_overview:
    left, right = st.columns([1.15, 1])

    with left:
        st.subheader("Από τα έσοδα στο καθαρό κέρδος")
        steps = [
            ("Έσοδα", report.revenue, "relative"),
            ("Μισθοί", -report.gross_salaries, "relative"),
            ("ΕΦΚΑ εργοδότη", -report.employer_efka, "relative"),
            ("Παραγωγή", -report.production_cost, "relative"),
            ("Λειτουργικά", -report.operating_costs, "relative"),
            ("Φόρος 22%", -report.corporate_tax, "relative"),
            ("Καθαρό κέρδος", 0, "total"),
        ]
        fig = go.Figure(go.Waterfall(
            x=[s[0] for s in steps], y=[s[1] for s in steps], measure=[s[2] for s in steps],
            text=[eur(report.revenue, 0)] + [eur(-s[1], 0) for s in steps[1:-1]]
                 + [eur(report.net_profit, 0)],
            textposition="outside", cliponaxis=False,
            increasing=dict(marker=dict(color=BLUE)),
            decreasing=dict(marker=dict(color=ORANGE)),
            totals=dict(marker=dict(color=BLUE_DARK)),
            connector=dict(line=dict(color=GRID, width=1)),
            hovertemplate="<b>%{x}</b><br>%{y:,.2f} €<extra></extra>",
        ))
        style_fig(fig, 420).update_layout(showlegend=False)
        fig.update_yaxes(tickformat=",.0f", ticksuffix=" €")
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
        st.caption("🟦 έσοδα · 🟧 έξοδα και φόροι · σκούρο μπλε: καθαρό αποτέλεσμα")

    with right:
        st.subheader("Κατανομή εξόδων")
        exp = sorted([
            ("Μικτοί μισθοί (14 μισθοί)", report.gross_salaries),
            ("Εργοδοτικές εισφορές ΕΦΚΑ", report.employer_efka),
            ("Κόστος παραγωγής", report.production_cost),
            ("Ενοίκιο", report.rent),
            ("Ρεύμα", report.electricity),
            ("Νερό", report.water),
        ], key=lambda e: e[1])
        total = report.total_expenses or 1
        fig = go.Figure(go.Bar(
            x=[e[1] for e in exp], y=[e[0] for e in exp], orientation="h",
            marker=dict(color=BLUE, line=dict(color="white", width=2)),
            text=[f"{eur(e[1], 0)} · {pct(e[1] / total, 1)}" for e in exp],
            textposition="outside", cliponaxis=False,
            customdata=[pct(e[1] / total, 1) for e in exp],
            hovertemplate="<b>%{y}</b><br>%{x:,.2f} €<br>%{customdata} των εξόδων<extra></extra>",
        ))
        style_fig(fig, 420)
        fig.update_xaxes(tickformat=",.0f", ticksuffix=" €",
                         range=[0, max(e[1] for e in exp) * 1.45 or 1])
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

    c1, c2, c3 = st.columns(3)
    c1.metric("Μικροτσίπ που πουλήθηκαν", f"{report.chips_produced:,}".replace(",", "."),
              border=True)
    c2.metric("Κέρδος προ φόρων", eur(report.profit_before_tax, 0), border=True)
    if report.net_profit > 0:
        c3.metric("Φόρος μερισμάτων 5% (αν διανεμηθούν)",
                  eur(report.net_profit * RULES.dividend_tax_rate, 0), border=True)
    else:
        c3.metric("Φόρος μερισμάτων 5%", eur(0, 0), border=True)

# ---- Μισθοδοσία ------------------------------------------------------------
with tab_payroll:
    pay = calc.employee_net_pay()
    employer_efka_year = pay.annual_gross * RULES.employer_efka_rate
    employer_cost_year = pay.annual_gross + employer_efka_year

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Κόστος / εργαζόμενο / μήνα", eur(employer_cost_year / 12), border=True,
              help="Κόστος εταιρείας: μικτός × 14/12 + εργοδοτικές εισφορές 21,79%.")
    m2.metric("Καθαρά ανά μισθό", eur(pay.net_per_payment), border=True,
              help="14 καταβολές τον χρόνο.")
    m3.metric("Συνολικό κόστος μισθοδοσίας", eur(report.payroll_cost, 0), border=True)
    m4.metric("Φτάνει στον εργαζόμενο",
              pct(pay.annual_net / employer_cost_year if employer_cost_year else 0, 1),
              border=True, help="Ποσοστό του κόστους εταιρείας που καταλήγει καθαρό στον εργαζόμενο.")

    st.subheader("Πού πηγαίνει το ετήσιο κόστος ενός εργαζομένου")
    parts = [
        ("Καθαρές αποδοχές", pay.annual_net, BLUE),
        ("Εισφορές εργαζομένου 13,37%", pay.annual_employee_efka, ORANGE),
        ("Φόρος μισθωτών", pay.annual_income_tax, AQUA),
        ("Εισφορές εργοδότη 21,79%", employer_efka_year, YELLOW),
    ]
    fig = go.Figure()
    for name, value, color in parts:
        fig.add_trace(go.Bar(
            x=[value], y=["Ανά εργαζόμενο"], orientation="h", name=name,
            marker=dict(color=color, line=dict(color="white", width=2)),
            text=[eur(value, 0)], textposition="inside", insidetextanchor="middle",
            hovertemplate=f"<b>{name}</b><br>%{{x:,.2f}} €<extra></extra>"))
    style_fig(fig, 200).update_layout(barmode="stack", margin=dict(l=10, r=20, t=50, b=10),
                                      legend_traceorder="normal")
    fig.update_yaxes(showticklabels=False)
    fig.update_xaxes(tickformat=",.0f", ticksuffix=" €")
    st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

    st.dataframe(pd.DataFrame({
        "Στοιχείο (ετήσια, ανά εργαζόμενο)": [
            "Μικτές αποδοχές (14 μισθοί)", "Εισφορές εργαζομένου", "Φορολογητέο",
            "Φόρος μισθωτών (κλίμακα 2026, χωρίς τέκνα)", "Καθαρές αποδοχές",
            "Εισφορές εργοδότη", "Συνολικό κόστος εταιρείας"],
        "Ποσό": [eur(v) for v in (pay.annual_gross, pay.annual_employee_efka,
                                   pay.annual_taxable, pay.annual_income_tax, pay.annual_net,
                                   employer_efka_year, employer_cost_year)],
    }), hide_index=True, width="stretch")

# ---- Τιμολόγια -------------------------------------------------------------
with tab_inv:
    if repo is None:
        st.error(f"**Τα προστατευμένα δεδομένα δεν φορτώθηκαν.** {integrity_error}", icon="🚨")
    else:
        st.success("🔒 Τα δεδομένα εμφανίζονται **μόνο για ανάγνωση**. Ο έλεγχος SHA-256 "
                   "πέρασε επιτυχώς σε αυτή τη φόρτωση.")
        for cust in repo.customers.values():
            with st.container(border=True):
                a, b, c = st.columns([2, 1, 1])
                a.markdown(f"**🏢 {cust.name}**  \n{cust.city}, {cust.country}")
                b.markdown(f"**ΑΦΜ / VAT**  \n{cust.vat_number}")
                c.markdown(f"**Email**  \n{cust.email}")

        invoices = repo.invoices
        i1, i2, i3 = st.columns(3)
        i1.metric("Τιμολόγια", len(invoices), border=True)
        i2.metric("Τιμολογημένα έσοδα", eur(repo.invoiced_revenue(), 0), border=True)
        i3.metric("ΦΠΑ (ενδοκοινοτική παράδοση)",
                  eur(sum(i.vat_amount for i in invoices), 0), border=True)

        st.subheader("Μηνιαία τιμολόγηση")
        fig = go.Figure(go.Bar(
            x=[f"{GREEK_MONTHS[i.issue_date.month - 1]} {i.issue_date.year}" for i in invoices],
            y=[i.net_amount for i in invoices],
            marker=dict(color=BLUE, line=dict(color="white", width=2)),
            customdata=[i.invoice_no for i in invoices],
            hovertemplate="<b>%{customdata}</b><br>%{x}<br>%{y:,.2f} €<extra></extra>"))
        style_fig(fig, 300)
        fig.update_yaxes(tickformat=",.0f", ticksuffix=" €")
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

        st.dataframe(
            pd.DataFrame([{
                "Αριθμός": i.invoice_no,
                "Ημερομηνία": i.issue_date.strftime("%d/%m/%Y"),
                "Πελάτης": i.customer_id,
                "Παλέτες": i.pallets,
                "Μικροτσίπ": i.chips,
                "Τιμή μονάδας": eur(i.unit_price),
                "Καθαρό": eur(i.net_amount),
                "ΦΠΑ": eur(i.vat_amount),
                "Σύνολο": eur(i.total_amount),
            } for i in invoices]),
            hide_index=True, width="stretch",
        )

# ---- Νομοθεσία -------------------------------------------------------------
with tab_law:
    st.subheader(f"Συντελεστές που εφαρμόζονται ({RULES.year})")
    st.dataframe(pd.DataFrame([
        ("Εργοδοτικές εισφορές e-ΕΦΚΑ", pct(RULES.employer_efka_rate), "Κόστος εταιρείας"),
        ("Εισφορές εργαζομένου e-ΕΦΚΑ", pct(RULES.employee_efka_rate),
         "Παρακράτηση από τον μικτό μισθό"),
        ("Μισθοί ανά έτος (δώρα Χριστουγέννων/Πάσχα, επίδομα αδείας)",
         f"{RULES.salaries_per_year:g}", "Μηνιαία πρόβλεψη ×14/12"),
        ("Φόρος εισοδήματος νομικών προσώπων (Α.Ε.)", pct(RULES.corporate_tax_rate, 0),
         "Επί του κέρδους προ φόρων"),
        ("Φόρος μερισμάτων", pct(RULES.dividend_tax_rate, 0), "Μόνο αν διανεμηθούν κέρδη"),
        ("Κλίμακα μισθωτών", "9 / 20 / 26 / 34 / 39 / 44%", "Μείωση φόρου 777 € (χωρίς τέκνα)"),
        ("ΦΠΑ πωλήσεων προς Ιρλανδία", pct(RULES.export_vat_rate, 0),
         "Ενδοκοινοτική παράδοση, άρθρο 28 Κώδικα ΦΠΑ"),
    ], columns=["Κανόνας", "Συντελεστής", "Εφαρμογή"]), hide_index=True,
        width="stretch")
    st.caption("Εκπαιδευτικό έργο με εικονικά δεδομένα. Για πραγματική χρήση απαιτείται "
               "έλεγχος από λογιστή.")
