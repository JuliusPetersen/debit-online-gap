"""Build the Excel model with live formulas: public/debit-online-gap-model.xlsx.

Run after analysis/fetch.py and analysis/model.py:
    .venv/bin/python analysis/build_workbook.py

Inputs are blue on light yellow, formulas black, links to other sheets green.
tests/test_workbook.py recalculates the file with the `formulas` package.
"""
import csv
import json
import pathlib

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

import bank_model as bm
import cache_values
import model as m

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "public" / "downloads" / "debit-online-gap-model.xlsx"
FACTS = json.loads((ROOT / "data" / "derived" / "facts.json").read_text())

INK = "1F2933"
HEAD_FILL = PatternFill("solid", fgColor="E4E7EB")
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")
INPUT_FONT = Font(name="Calibri", size=11, color="0000FF")
LINK_FONT = Font(name="Calibri", size=11, color="008000")
BODY = Font(name="Calibri", size=11, color=INK)
BOLD = Font(name="Calibri", size=11, color=INK, bold=True)
TITLE = Font(name="Calibri", size=16, color=INK, bold=True)
NOTE = Font(name="Calibri", size=10, color="52606D", italic=True)
THIN = Border(bottom=Side(style="thin", color="CBD2D9"))
WRAP = Alignment(wrap_text=True, vertical="top")

PCT1, PCT0, INT, EUR0, EUR3, DEC1 = "0.0%", "0%", "#,##0", "€#,##0", "€0.000", "0.0"

COUNTRY_NAMES = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany",
    "DK": "Denmark", "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece",
    "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg",
    "LV": "Latvia", "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania",
    "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia", "B0": "EU", "U2": "Euro area",
}


def header(ws, row, labels, widths=None):
    for i, label in enumerate(labels, start=1):
        c = ws.cell(row=row, column=i, value=label)
        c.font, c.fill, c.alignment = BOLD, HEAD_FILL, WRAP
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w


def put(ws, ref, value, fmt=None, font=BODY, fill=None):
    c = ws[ref]
    c.value = value
    c.font = font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    return c


def inp(ws, ref, value, fmt=None):
    return put(ws, ref, value, fmt, INPUT_FONT, INPUT_FILL)


def link(ws, ref, formula, fmt=None):
    return put(ws, ref, formula, fmt, LINK_FONT)


def countries_sheet(wb, rows):
    ws = wb.create_sheet("Countries")
    ws["A1"].value, ws["A1"].font = "Debit cards used online, by country of the issuing bank, H2 2025", TITLE
    ws["A2"].value, ws["A2"].font = ("Source: ECB Data Portal, dataset PCP (cards issued in each country, payer's PSP view). "
                                     "Counts in payments, values in euro. Shares are formulas on the raw counts."), NOTE
    cols = ["Code", "Country", "Remote debit payments H2 2025", "Non-remote debit payments H2 2025",
            "Remote debit value H2 2025 (€)", "Non-remote debit value H2 2025 (€)",
            "Remote card payments, all card types H2 2025", "Remote debit payments H1 2025", "Population 1 Jan 2025",
            "Online share of debit payments (count)", "Online share of debit payments (value)",
            "Debit share of remote card payments", "Remote debit payments per inhabitant 2025", "Average remote debit payment (€)"]
    header(ws, 4, cols, [7, 13, 16, 16, 18, 18, 18, 16, 15, 14, 14, 14, 14, 14])
    latest = {r["area"]: r for r in rows if r["period"] == m.LATEST}
    h1 = {r["area"]: r for r in rows if r["period"] == "2025-S1"}
    areas = sorted((a for a in latest if a in m.EU27), key=lambda a: latest[a]["online_share_n"]) + ["B0", "U2"]
    refs = {}
    for i, a in enumerate(areas):
        r = 5 + i
        L, H = latest[a], h1.get(a, {})
        remote_all = sum(L[f"{fn}_R_n"] or 0 for fn in m.FUNCTIONS.values())
        vals = [a, COUNTRY_NAMES.get(a, a), L["debit_R_n"], L["debit_NR_n"], L["debit_R_eur"], L["debit_NR_eur"],
                remote_all, H.get("debit_R_n"), L.get("population")]
        fmts = [None, None, INT, INT, EUR0, EUR0, INT, INT, INT]
        for j, (v, f) in enumerate(zip(vals, fmts), start=1):
            put(ws, f"{get_column_letter(j)}{r}", v, f, BOLD if a == "DE" else BODY)
        put(ws, f"J{r}", f"=C{r}/(C{r}+D{r})", PCT1)
        put(ws, f"K{r}", f'=IF(F{r}>0,E{r}/(E{r}+F{r}),"")', PCT1)
        put(ws, f"L{r}", f"=C{r}/G{r}", PCT1)
        put(ws, f"M{r}", f'=IF(AND(H{r}>0,I{r}>0),(C{r}+H{r})/I{r},"")', DEC1)
        put(ws, f"N{r}", f"=E{r}/C{r}", "€0.00")
        refs[a] = r
    last = 5 + len(areas)
    ws[f"A{last + 1}"].value = ("Sorted from lowest to highest online share. EU countries without a split by card function "
                                "in the public data are not listed. EU and euro area aggregates at the bottom; "
                                "EU population is EU27_2020 from Eurostat.")
    ws[f"A{last + 1}"].font = NOTE
    ws.freeze_panes = "C5"
    return ws, refs


def trend_sheet(wb, rows):
    ws = wb.create_sheet("Trend")
    ws["A1"].value, ws["A1"].font = "Online share of debit card payments (count), by half-year", TITLE
    ws["A2"].value, ws["A2"].font = "Source: ECB Data Portal, dataset PCP. Formula = remote / (remote + non-remote).", NOTE
    areas = ["DE", "AT", "BE", "FR", "B0"]
    periods = sorted({r["period"] for r in rows if r["area"] == "DE"})
    header(ws, 4, ["Half-year"] + [f"{COUNTRY_NAMES[a]} remote" for a in areas] + [f"{COUNTRY_NAMES[a]} non-remote" for a in areas]
           + [f"{COUNTRY_NAMES[a]} online share" for a in areas], [11] + [13] * 15)
    by = {(r["area"], r["period"]): r for r in rows}
    for i, p in enumerate(periods):
        r = 5 + i
        put(ws, f"A{r}", p)
        for j, a in enumerate(areas):
            rc, nc, sc = get_column_letter(2 + j), get_column_letter(7 + j), get_column_letter(12 + j)
            put(ws, f"{rc}{r}", by[(a, p)]["debit_R_n"], INT)
            put(ws, f"{nc}{r}", by[(a, p)]["debit_NR_n"], INT)
            put(ws, f"{sc}{r}", f"={rc}{r}/({rc}{r}+{nc}{r})", PCT1)
    end = 4 + len(periods)
    put(ws, f"A{end + 2}", "Germany growth in remote debit payments, first to last half-year", font=BOLD)
    put(ws, f"F{end + 2}", f"=B{end}/B5", '0.0"x"')
    return ws


def germany_sheet(wb, cp):
    ws = wb.create_sheet("Germany")
    ws["A1"].value, ws["A1"].font = "Germany: remote card payments by card type and where the merchant's provider sits", TITLE
    ws["A2"].value, ws["A2"].font = ("Source: ECB Data Portal, dataset PCP, cards issued in Germany. Domestic = payee's provider in Germany; "
                                     "abroad = payee's provider outside Germany."), NOTE
    header(ws, 4, ["Half-year", "Debit, domestic", "Debit, abroad", "Delayed debit, domestic", "Delayed debit, abroad",
                   "Credit, domestic", "Credit, abroad", "Debit abroad share", "Debit as share of remote card payments"],
           [11, 15, 15, 15, 15, 15, 15, 14, 16])
    for i, row in enumerate(cp):
        r = 5 + i
        put(ws, f"A{r}", row["period"])
        for j, key in enumerate(["debit_R_domestic_n", "debit_R_abroad_n", "delayed_debit_R_domestic_n",
                                 "delayed_debit_R_abroad_n", "credit_R_domestic_n", "credit_R_abroad_n"]):
            put(ws, f"{get_column_letter(2 + j)}{r}", row[key], INT)
        put(ws, f"H{r}", f"=C{r}/(B{r}+C{r})", PCT1)
        put(ws, f"I{r}", f"=(B{r}+C{r})/SUM(B{r}:G{r})", PCT1)
    end = 4 + len(cp)
    put(ws, f"A{end + 2}", "Domestic remote debit payments, growth over one year", font=BOLD)
    put(ws, f"F{end + 2}", f"=B{end}/B{end - 2}-1", PCT0)
    return ws


def inputs_sheet(wb, crefs):
    ws = wb.create_sheet("Inputs", 1)
    ws["A1"].value, ws["A1"].font = "Inputs for one illustrative bank", TITLE
    ws["A2"].value, ws["A2"].font = "Blue on yellow = input you can change. Green = linked from the data sheets. Replace with the bank's own data.", NOTE
    header(ws, 4, ["Input", "Value", "Unit", "Source or reasoning"], [58, 14, 22, 90])
    I = bm.INPUTS
    de, at = crefs["DE"], crefs["AT"]
    rows = [
        ("customers", "Current-account customers with a debit card", I["customers"], INT, "customers", "Illustrative size of a large regional bank; replace with the bank's figure", "input"),
        ("baseline", "Remote debit payments per customer today", f"=Countries!M{de}", DEC1, "payments per year", "German average per inhabitant 2025 (ECB, Eurostat). A bank's own figure will differ", "link"),
        ("ticket", "Average remote debit payment", f"=Countries!N{de}", "€0.00", "€", "Germany, H2 2025 (ECB)", "link"),
        ("interchange", "Debit interchange rate", I["interchange"], "0.00%", "share of value", "EEA cap for consumer debit, Regulation (EU) 2015/751 Art. 3", "input"),
        ("scheme", "Scheme and processing cost per payment", I["scheme_cost_per_payment_eur"], EUR3, "€ per payment", "Assumption. The bank's own scheme contract decides this", "input"),
        ("fraud", "Remote card fraud rate", I["fraud_rate"], "0.000%", "share of value", "EEA 2024, EBA and ECB 2025 Report on Payment Fraud", "input"),
        ("fraud_share", "Share of fraud losses carried by the bank", I["fraud_share_bank"], PCT0, "share", "Assumption. The report says cardholders carried 38% of card fraud losses in 2024; the rest is split between providers and merchants", "input"),
        ("subst", "Share of new debit value that replaces the bank's own credit card", I["substitution_share"], PCT0, "share", "Assumption. Test in the pilot by tracking credit card use of treated customers", "input"),
        ("credit_ic", "Credit card interchange rate", I["credit_interchange"], "0.00%", "share of value", "EEA cap for consumer credit, Regulation (EU) 2015/751 Art. 4", "input"),
        ("overlap", "Overlap between levers (customers reached twice)", I["overlap_haircut"], PCT0, "haircut", "Assumption", "input"),
        ("ceiling", "Sanity ceiling: Austria per inhabitant", f"=Countries!M{at}", DEC1, "payments per year", "Austria 2025 (ECB, Eurostat). The result should stay below this", "link"),
    ]
    refs = {}
    for i, (key, label, value, fmt, unit, src, kind) in enumerate(rows):
        r = 5 + i
        put(ws, f"A{r}", label)
        (inp if kind == "input" else link)(ws, f"B{r}", value, fmt)
        put(ws, f"C{r}", unit)
        put(ws, f"D{r}", src).alignment = WRAP
        refs[key] = f"Inputs!$B${r}"
    ws.freeze_panes = "A5"
    return ws, refs


def levers_sheet(wb, iref):
    ws = wb.create_sheet("Levers", 2)
    ws["A1"].value, ws["A1"].font = "Five levers. Every value here is a hypothesis to test in a pilot", TITLE
    ws["A2"].value, ws["A2"].font = ("Extra remote payments per year = customers x reach x adoption x extra payments per adopter. "
                                     "Reach = share of all customers the lever can touch."), NOTE
    header(ws, 4, ["ID", "Lever", "Who it reaches", "Reach", "Adoption low", "Adoption base", "Adoption high",
                   "Extra payments per adopter low", "base", "high", "Extra payments low", "Extra payments base",
                   "Extra payments high", "KPI to track", "Customers who change low", "base", "high"],
           [5, 44, 52, 9, 10, 10, 10, 12, 8, 8, 14, 14, 14, 44, 14, 10, 10])
    for i, l in enumerate(bm.LEVERS):
        r = 5 + i
        put(ws, f"A{r}", l["id"], font=BOLD)
        put(ws, f"B{r}", l["name"]).alignment = WRAP
        put(ws, f"C{r}", l["who"]).alignment = WRAP
        inp(ws, f"D{r}", l["reach"], PCT0)
        for j, s in enumerate(bm.SCENARIOS):
            inp(ws, f"{get_column_letter(5 + j)}{r}", l["adoption"][s], PCT0)
            inp(ws, f"{get_column_letter(8 + j)}{r}", l["uplift"][s], INT)
            put(ws, f"{get_column_letter(11 + j)}{r}",
                f"={iref['customers']}*D{r}*{get_column_letter(5 + j)}{r}*{get_column_letter(8 + j)}{r}", INT)
        put(ws, f"N{r}", l["kpi"]).alignment = WRAP
        for j in range(3):
            put(ws, f"{get_column_letter(15 + j)}{r}", f"={iref['customers']}*D{r}*{get_column_letter(5 + j)}{r}", INT)
        ws.row_dimensions[r].height = 48
    end = 4 + len(bm.LEVERS)
    put(ws, f"B{end + 1}", "Sum before overlap", font=BOLD)
    for c in "KLMOPQ":
        put(ws, f"{c}{end + 1}", f"=SUM({c}5:{c}{end})", INT, BOLD)
    ws.freeze_panes = "C5"
    return ws, end + 1


def results_sheet(wb, iref, sum_row):
    ws = wb.create_sheet("Results", 3)
    ws["A1"].value, ws["A1"].font = "What the levers add per year, three scenarios", TITLE
    ws["A2"].value, ws["A2"].font = "All formulas. Change the yellow cells on Inputs and Levers.", NOTE
    header(ws, 4, ["Per year", "Low", "Base", "High", "How it is calculated"], [52, 16, 16, 16, 70])
    lines = [
        ("Extra remote debit payments (after overlap)", "=Levers!{c}%d*(1-%s)" % (sum_row, iref["overlap"]), INT, "Sum of levers x (1 - overlap)"),
        ("Extra value paid online by debit card", "={col}5*%s" % iref["ticket"], EUR0, "Payments x average payment"),
        ("Interchange income", "={col}6*%s" % iref["interchange"], EUR0, "Value x debit interchange"),
        ("Scheme and processing cost", "={col}5*%s" % iref["scheme"], EUR0, "Payments x cost per payment"),
        ("Fraud cost carried by the bank", "={col}6*%s*%s" % (iref["fraud"], iref["fraud_share"]), EUR0, "Value x fraud rate x bank share"),
        ("Credit card interchange lost to substitution", "={col}6*%s*%s" % (iref["subst"], iref["credit_ic"]), EUR0, "Value x substitution share x credit interchange"),
        ("Net contribution from interchange", "={col}7-{col}8-{col}9-{col}10", EUR0, "This is also the yearly budget interchange alone could pay for"),
        ("Net contribution per extra payment", "={col}11/{col}5", EUR3, ""),
        ("Remote debit payments today", "=%s*%s" % (iref["baseline"], iref["customers"]), INT, "Customers x payments per customer today"),
        ("Uplift on today's online debit use", "={col}5/{col}13", PCT0, ""),
        ("Remote debit payments per customer after the levers", "=%s+{col}5/%s" % (iref["baseline"], iref["customers"]), DEC1, ""),
        ("Stays below the Austria ceiling", "={col}15<=%s" % iref["ceiling"], None, "Sanity check: TRUE expected"),
        ("Customers who change how they pay (after overlap)", "=Levers!{a}%d*(1-%s)" % (sum_row, iref["overlap"]), INT, "Customers x reach x adoption, summed, x (1 - overlap)"),
        ("Net contribution per customer who changes", "={col}11/{col}17", EUR3, "What interchange leaves after costs per new online debit user and year"),
    ]
    for i, (label, f, fmt, how) in enumerate(lines):
        r = 5 + i
        put(ws, f"A{r}", label, font=BOLD if r in (5, 11) else BODY)
        for c, lc, ac in zip("BCD", "KLM", "OPQ"):
            put(ws, f"{c}{r}", f.replace("{c}", lc).replace("{a}", ac).replace("{col}", c), fmt, BOLD if r in (5, 11) else BODY)
        put(ws, f"E{r}", how, font=NOTE)
        ws[f"A{r}"].border = THIN
    put(ws, "A20", "Reading", font=BOLD)
    put(ws, "A21", ("At a 0.2% interchange cap, each extra online debit payment earns the bank a few cents after costs, "
                    "and each customer who changes how they pay brings well under one euro a year. Interchange alone cannot fund "
                    "an expensive programme. Start with the cheapest levers, above all online payments on at delivery in the "
                    "2027 reissue, and judge them on active online users."))
    ws.merge_cells("A21:E23")
    ws["A21"].alignment = WRAP
    return ws


def pilot_sheet(wb):
    ws = wb.create_sheet("Pilot", 4)
    ws["A1"].value, ws["A1"].font = "Pilot size for lever L1 (online on at delivery), randomised at reissue", TITLE
    ws["A2"].value, ws["A2"].font = "Two-sample test of proportions, two-sided. KPI: share of reissued cards with a remote payment within 90 days.", NOTE
    header(ws, 4, ["Parameter", "Value", "Note"], [50, 12, 70])
    P = bm.PILOT
    rows = [("Share in control group with a remote payment in 90 days", P["p_control"], PCT0, "Assumption until the bank's own baseline is known"),
            ("Smallest lift worth detecting (percentage points)", P["lift_pp"], PCT0, "Smallest lift the pilot detects with 80% power. Rollout needs a significant lift"),
            ("z for 5% significance, two-sided", P["alpha_z"], "0.000", ""),
            ("z for 80% power", P["power_z"], "0.000", "")]
    for i, (label, v, fmt, note) in enumerate(rows):
        r = 5 + i
        put(ws, f"A{r}", label)
        inp(ws, f"B{r}", v, fmt)
        put(ws, f"C{r}", note, font=NOTE)
    put(ws, "A10", "Treatment share", font=BODY)
    put(ws, "B10", "=B5+B6", PCT0)
    put(ws, "A11", "Pooled share", font=BODY)
    put(ws, "B11", "=(B5+B10)/2", "0.000")
    put(ws, "A12", "Customers needed per group", font=BOLD)
    put(ws, "B12", "=ROUNDUP((B7*SQRT(2*B11*(1-B11))+B8*SQRT(B5*(1-B5)+B10*(1-B10)))^2/(B10-B5)^2,0)", INT, BOLD)
    put(ws, "C12", "With about a quarter of cards reissued per year, a bank with 500,000 customers reissues roughly 10,000 cards a month, so both groups fill within weeks.", font=NOTE)
    return ws


def issuers_sheet(wb):
    path = ROOT / "research" / "issuer_benchmark.csv"
    if not path.exists():
        return None
    ws = wb.create_sheet("Issuers")
    ws["A1"].value, ws["A1"].font = "What German issuers do today (checked on the banks' own pages, 16 and 17 Dec 2026)", TITLE
    ws["A2"].value, ws["A2"].font = "on = the page says the card works online without any step. not stated = the pages opened do not say. Full quotes and URLs in research/issuer_benchmark.csv.", NOTE
    cols = ["group", "bank", "card_short", "online_short", "apple_short", "google_short", "ctp_short", "card_fee", "online_default_quote", "sources"]
    header(ws, 4, ["Group", "Bank", "Debit card", "Online payments at delivery", "Apple Pay", "Google Pay", "Click to Pay",
                   "Card fee", "Quote on online payments", "Sources"], [18, 30, 30, 16, 14, 18, 16, 34, 50, 60])
    with open(path, newline="") as f:
        for i, row in enumerate(csv.DictReader(f)):
            for j, c in enumerate(cols, start=1):
                put(ws, f"{get_column_letter(j)}{5 + i}", row[c]).alignment = WRAP
    ws.freeze_panes = "B5"
    return ws


def checks_sheet(wb, crefs, lever_end):
    ws = wb.create_sheet("Checks")
    ws["A1"].value, ws["A1"].font = "Checks (all should be TRUE)", TITLE
    header(ws, 3, ["Check", "Result"], [80, 12])
    de = crefs["DE"]
    checks = [
        ("Germany online share recomputed here equals analysis/model.py", f"=ABS(Countries!J{de}-{FACTS['de_online_share_n']})<0.000001"),
        ("Austria online share recomputed here equals analysis/model.py", f"=ABS(Countries!J{crefs['AT']}-{FACTS['at_online_share_n']})<0.000001"),
        ("Every reach value is between 0 and 1", f"=AND(MIN(Levers!D5:D{lever_end})>=0,MAX(Levers!D5:D{lever_end})<=1)"),
        ("Adoption is ordered low <= base <= high for every lever",
         "=AND(" + ",".join(f"Levers!E{r}<=Levers!F{r},Levers!F{r}<=Levers!G{r}" for r in range(5, lever_end + 1)) + ")"),
        ("Extra payments per adopter ordered low <= base <= high",
         "=AND(" + ",".join(f"Levers!H{r}<=Levers!I{r},Levers!I{r}<=Levers!J{r}" for r in range(5, lever_end + 1)) + ")"),
        ("All scenarios stay below the Austria ceiling", "=AND(Results!B16,Results!C16,Results!D16)"),
    ]
    for i, (label, f) in enumerate(checks):
        put(ws, f"A{4 + i}", label)
        put(ws, f"B{4 + i}", f)
    r = 4 + len(checks)
    put(ws, f"A{r + 1}", "All checks pass", font=BOLD)
    put(ws, f"B{r + 1}", f"=AND(B4:B{r - 1})", font=BOLD)
    return ws


def cover_sheet(wb):
    ws = wb.active
    ws.title = "Cover"
    ws.column_dimensions["A"].width = 120
    base = bm.scenario("base")
    lines = [
        ("Why German debit cards stay offline, and what one bank can do in 2027", TITLE),
        ("Independent work sample by Julius Petersen, December 2026. Public data only. Not affiliated with, commissioned or endorsed by Visa or any bank named.", NOTE),
        ("", BODY),
        ("Question", BOLD),
        ("How can a German retail bank grow the online use of its debit cards in 2027?", BODY),
        ("", BODY),
        ("Answer in three lines", BOLD),
        (f"1. In H2 2025 only {FACTS['de_online_share_n']:.1%} of debit card payments by German-issued cards were made online, against {FACTS['eu_online_share_n']:.1%} in the EU and {FACTS['at_online_share_n']:.1%} in Austria (ECB).", BODY),
        ("2. Many girocards cannot pay online, and most others need a setup step first. The last Maestro co-badged girocards expire at the end of 2027, so banks reissue those cards anyway.", BODY),
        (f"3. Five levers could add about {base['uplift_vs_baseline']:.0%} to a bank's online debit payments in the base case. Interchange leaves little after costs, so the cheapest levers come first.", BODY),
        ("", BODY),
        ("How to read this file", BOLD),
        ("Inputs: bank size and economics. Levers: the five hypotheses with low, base and high values. Results: payments, value and net contribution per year. Pilot: sample size for the first test.", BODY),
        ("Countries, Trend, Germany: ECB data behind the answer, shares computed by formula. Issuers: what 23 German banks and groups do today. Checks: internal checks.", BODY),
        ("Colours: blue on yellow = input, black = formula, green = linked from a data sheet.", BODY),
        ("", BODY),
        ("Sources", BOLD),
        ("ECB Data Portal (PCP, PCN), Eurostat (population), Deutsche Bundesbank (Monatsbericht Dec 2025; Zahlungsverhalten in Deutschland 2025), EBA and ECB 2025 Report on Payment Fraud, Regulation (EU) 2015/751, issuer websites. Full list: sources.md in the repository.", BODY),
    ]
    for i, (text, font) in enumerate(lines, start=1):
        c = ws.cell(row=i, column=1, value=text)
        c.font, c.alignment = font, WRAP


def main():
    rows, _ = m.build_indicators()
    cp = m.de_counterpart()
    wb = Workbook()
    cover_sheet(wb)
    _, crefs = countries_sheet(wb, rows)
    trend_sheet(wb, rows)
    germany_sheet(wb, cp)
    _, iref = inputs_sheet(wb, crefs)
    _, sum_row = levers_sheet(wb, iref)
    results_sheet(wb, iref, sum_row)
    pilot_sheet(wb)
    issuers_sheet(wb)
    checks_sheet(wb, crefs, sum_row - 1)
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print("wrote", OUT, "with", cache_values.cache(OUT), "cached values")


if __name__ == "__main__":
    main()
