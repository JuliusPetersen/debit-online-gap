"""Slide content for the deck, computed from facts.json, the bank model and the issuer benchmark.

Two renderers use it: build_deck.py (PowerPoint with native, editable charts) and
build_slides_html.py (HTML slides for the PDF and the web page). Every number on a slide
comes from here, so the PowerPoint, the PDF and the page cannot disagree.
"""
import csv
import json
import pathlib
from collections import Counter

import bank_model as bm
import model as m

ROOT = pathlib.Path(__file__).resolve().parents[1]
F = json.loads((ROOT / "data" / "derived" / "facts.json").read_text())

HIGHLIGHT = "#257DE0"  # Germany
PEER_1 = "#F47230"  # Austria
PEER_2 = "#00B894"  # Belgium
NEUTRAL = "#9AA5B1"  # other countries, EU reference
INK = "#1F2933"
MUTED = "#52606D"

AUTHOR = "Independent work sample by Julius Petersen, December 2026. Public data only."
INDEPENDENCE = "Not affiliated with, commissioned or endorsed by Visa or any bank named."

NAMES = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany",
    "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece", "HR": "Croatia",
    "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia",
    "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SI": "Slovenia",
    "SK": "Slovakia", "B0": "EU",
}


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def mio(x):
    return f"{x / 1e6:,.0f}m"


def eur_k(x):
    return f"€{round(x, -3):,.0f}"


def count(x):
    return f"{x / 1e6:.1f}m" if x >= 1e6 else f"{x / 1e3:,.0f}k"


def eur_m(x):
    return f"€{x / 1e6:,.0f}m"


def _rows():
    rows, _ = m.build_indicators()
    return rows


def ranking():
    latest = [r for r in _rows() if r["period"] == m.LATEST and (r["area"] in m.EU27 or r["area"] == "B0")]
    latest.sort(key=lambda r: r["online_share_n"])
    return [(NAMES[r["area"]], r["online_share_n"], r["area"]) for r in latest]


def trend():
    rows = _rows()
    periods = sorted({r["period"] for r in rows if r["area"] == "DE"})
    by = {(r["area"], r["period"]): r["online_share_n"] for r in rows}
    labels = [p.replace("-S", " H") for p in periods]
    series = [(NAMES[a], [by[(a, p)] for p in periods], c) for a, c in
              (("DE", HIGHLIGHT), ("AT", PEER_1), ("BE", PEER_2), ("B0", NEUTRAL))]
    return labels, series


def counterpart():
    cp = m.de_counterpart()
    labels = [r["period"].replace("-S", " H") for r in cp]
    return labels, [("Acquirer in Germany", [r["debit_R_domestic_n"] / 1e6 for r in cp], HIGHLIGHT),
                    ("Acquirer abroad", [r["debit_R_abroad_n"] / 1e6 for r in cp], NEUTRAL)], cp


def issuers():
    with open(ROOT / "research" / "issuer_benchmark.csv", newline="") as f:
        return list(csv.DictReader(f))


def issuer_summary():
    rows = issuers()
    groups = ["Sparkassen", "Cooperative banks", "Private and direct banks"]
    table = []
    for g in groups + ["All"]:
        sel = rows if g == "All" else [r for r in rows if r["group"] == g]
        c = Counter(r["online_short"] for r in sel)
        table.append([g if g != "All" else "All 23", str(len(sel)), str(c["on"]), str(c["setup needed"]), str(c["not stated"])])
    return table, rows


def slides():
    base, low, high = bm.scenario("base"), bm.scenario("low"), bm.scenario("high")
    n_pilot = bm.pilot_sample_size()
    rank = ranking()
    de_pos = [a for _, _, a in rank if a != "B0"].index("DE") + 1
    n_countries = len([a for _, _, a in rank if a != "B0"])
    cp_labels, cp_series, cp = counterpart()
    cp_first, cp_last = cp[0], cp[-1]
    dom_growth = cp_last["debit_R_domestic_n"] / cp_first["debit_R_domestic_n"]
    itable, irows = issuer_summary()
    c_all = Counter(r["online_short"] for r in irows)
    stated = c_all["on"] + c_all["setup needed"]
    lever_vals = [bm.lever_payments(lv, "base") for lv in bm.LEVERS]
    t_labels, t_series = trend()
    reissue_per_month = bm.INPUTS["customers"] * bm.LEVERS[0]["reach"] / 12

    S = []
    S.append({
        "kind": "title",
        "title": "Why German debit cards stay offline",
        "subtitle": "And how one bank can use the 2027 card reissue to change that",
        "lines": [AUTHOR, INDEPENDENCE],
    })
    S.append({
        "kind": "bullets",
        "title": "Germans rarely pay online with their debit card. The 2027 reissue gives banks a cheap moment to change that",
        "bullets": [
            f"Germany is second lowest of {n_countries} EU countries with data, at {pct(F['de_online_share_n'])} in H2 2025 against {pct(F['eu_online_share_n'])} in the EU and {pct(F['at_online_share_n'])} in Austria.",
            f"Use is growing fast from a low base, with {F['de_remote_debit_growth_x']:.1f} times as many online debit payments as in H1 2022. Germany now stands where Austria stood in mid-2022, about three years after Austria began replacing Maestro with Debit Mastercard.",
            f"One barrier sits in the card. A girocard without a Visa or Mastercard co-badge cannot pay online. Of the {stated} issuers whose pages state the default, {c_all['setup needed']} ask for a setup step before the first online payment.",
            f"Banks reissue cards in 2027 anyway, because the last Maestro co-badged girocards expire at the end of the year. Five levers could lift one bank's online debit payments by about {pct(base['uplift_vs_baseline'], 0)} in the base case ({pct(low['uplift_vs_baseline'], 0)} to {pct(high['uplift_vs_baseline'], 0)}).",
            f"With interchange capped at 0.2%, the extra income is small. A bank with {bm.INPUTS['customers']:,} customers would net about {eur_k(base['net_eur'])} a year in the base case. Start with the cheapest levers and test the first one, online payments on at delivery, in a randomised pilot of about {round(n_pilot, -2):,} customers per group.",
        ],
        "source": "Sources: ECB Data Portal (PCP), Eurostat, banks' own web pages (checked 16 and 17 Dec 2026), EURO Kartensysteme, Regulation (EU) 2015/751. Lever sizes are hypotheses.",
    })
    S.append({
        "kind": "chart",
        "title": f"Germany has the second lowest online share of debit card payments in the EU",
        "chart": {"type": "hbar", "categories": [n for n, _, _ in rank], "values": [v for _, v, _ in rank],
                  "colors": [HIGHLIGHT if a == "DE" else (INK if a == "B0" else NEUTRAL) for _, _, a in rank],
                  "format": "pct", "label": "Online share of debit card payments, by number, H2 2025"},
        "notes": [
            "Online share = online (remote) debit payments divided by all debit payments, for cards issued in each country.",
            f"By value Germany reaches {pct(F['de_online_share_eur'])}, again second lowest.",
            "The Netherlands is lowest because iDEAL, not the card, is the usual way to pay online there.",
            f"Per inhabitant in 2025: {F['de_remote_debit_per_capita_2025']:.0f} online debit payments in Germany, {F['at_remote_debit_per_capita_2025']:.0f} in Austria, {F['eu_remote_debit_per_capita_2025']:.0f} in the EU.",
        ],
        "source": "Source: ECB Data Portal, dataset PCP, cards issued in each country, H2 2025; Eurostat population. Denmark and Sweden have no split by card type in the public data.",
    })
    S.append({
        "kind": "chart",
        "title": "Online debit use in Germany has tripled since 2022, but Germany is still about three years behind Austria",
        "chart": {"type": "line", "categories": t_labels, "series": t_series, "format": "pct",
                  "label": "Online share of debit card payments, by number"},
        "notes": [
            f"German online debit payments rose from {mio(F['de_remote_debit_n_first'])} in H1 2022 to {mio(F['de_remote_debit_n'])} in H2 2025 per half-year.",
            f"Austria had Germany's current share ({pct(F['de_online_share_n'])}) around mid-2022.",
            "Austrian banks began replacing Maestro with Debit Mastercard in April 2019, and Raiffeisen followed in 2021. The new cards worked online from the start.",
            "Austria is an analogue, not a forecast. Its curve also reflects platform growth and habits.",
        ],
        "source": "Sources: ECB Data Portal, dataset PCP; OeNB; Mastercard Austria press releases (4 Apr 2019, 2 Aug 2021).",
    })
    S.append({
        "kind": "chart",
        "title": "Most online debit payments are acquired abroad, and few Germans choose debit at a checkout",
        "chart": {"type": "stacked", "categories": cp_labels, "series": cp_series, "format": "mio",
                  "label": "Online debit payments by German-issued cards, millions per half-year, by where the merchant's acquirer sits"},
        "notes": [
            f"{pct(F['de_remote_debit_abroad_share_n'], 0)} of German online debit payments in H2 2025 went to merchants whose acquirer sits outside Germany. That includes platforms that settle from other EU countries, and can include German shops acquired from abroad. The data cannot tell them apart.",
            f"Payments acquired in Germany have grown {dom_growth:.1f} times since H1 2022.",
            "At the checkout, the Bundesbank payment diary 2025 finds Visa or Mastercard debit in only 4% of online purchases and PayPal and similar methods in 50%. A card behind PayPal counts as PayPal there.",
            f"Debit is {pct(F['de_debit_share_of_remote_cards_n'], 0)} of German online card payments, against {pct(F['eu_debit_share_of_remote_cards_n'], 0)} in the EU.",
        ],
        "source": "Sources: ECB Data Portal, dataset PCP (counterpart area of the payee's provider); Deutsche Bundesbank, Zahlungsverhalten in Deutschland 2025 (17 Jun 2026).",
    })
    S.append({
        "kind": "table",
        "title": "One barrier sits in the card. Most issuers that state the default ask for a setup step before the first online payment",
        "table": {"header": ["Issuers checked", "Number", "Online on at delivery", "Setup step needed", "Not stated"],
                  "rows": itable, "widths": [3.2, 1.2, 1.7, 1.7, 1.4]},
        "notes": [
            "A girocard without a Visa Debit or Debit Mastercard co-badge works only in stores. Sparkassen put their card into Google Wallet on 2 Dec 2026, but online and in-app payments still need the co-badge.",
            "Commerzbank's help page says its girocard works online from delivery. An older FAQ still describes a step, so the newer page counts. Openbank says no activation is needed.",
            "Direct banks give a Visa or Mastercard debit card as standard. They charge extra for a girocard, for example ING €1.49 and comdirect €1 a month.",
            "Sparkassen already drop the registration for pushTAN customers who accept the 3-D Secure terms when they order the card.",
            "1822direkt still names V PAY as the co-badge, which does not work online.",
        ],
        "source": "Source: banks' own web pages, checked 16 and 17 Dec 2026, full list with quotes in the Excel model. Not stated means the pages opened do not say. The Sparkassen rows count as setup needed because the step is the default for everyone else. A bank counts as on only if its page says the card works online without any step. Deutsche Bank auto-enrols 3-D Secure but does not state the online default. The Sparkassen and cooperative rows include each group's own page and three or four of its institutes.",
    })
    S.append({
        "kind": "table",
        "title": "The 2027 Maestro reissue is the activation moment for German issuers",
        "table": {"header": ["When", "What changes", "What it means for online debit", "Status"],
                  "rows": [
                      ["20 Nov 2026", "Consumer Credit Directive applies. Buy now pay later and invoice through third parties need a credit check", "Some friction moves to deferred payment, so debit may gain at some shops (hypothesis)", "In force"],
                      ["2 Dec 2026", "Sparkassen-Card in Google Wallet", "More wallet use, but online only through the co-badge", "Live"],
                      ["10 Dec 2026", "Digital euro, provisional deal between Council and Parliament", "Long-term rival online, with no issuance year fixed", "Deal, adoption pending"],
                      ["Spring 2027", "girocard in merchant apps", "A national online option competes with the co-badge", "Plan, pilot agreed"],
                      ["From 2027", "Wero at the point of sale, step by step (online since Nov 2025)", "Banks will promote their own wallet too", "Announced"],
                      ["End 2027", "Last Maestro co-badged girocards expire", "Every remaining Maestro card is reissued, so this is the activation moment", "Confirmed"],
                  ], "widths": [1.4, 3.8, 3.8, 1.8]},
        "notes": [],
        "source": "Sources: BaFin; S-Payment and DSGV (2 Dec 2026); Council of the EU (10 Dec 2026); EURO Kartensysteme (24 Jun 2026, 1 Jun 2023); Techbook citing dpa (24 Jun 2026); EPI (17 Nov 2025, 16 Sep 2026).",
    })
    S.append({
        "kind": "table",
        "title": "Five levers to get the new card used online, each a hypothesis to test",
        "table": {"header": ["Lever", "Hypothesis", "KPI", "Build effort (rough judgement)"],
                  "rows": [
                      ["L1 Online payments on at delivery for every reissued card", "Customers keep defaults. A card that works online gets used online", bm.LEVERS[0]["kpi"], "Low to medium (automatic 3-D Secure enrolment with the banking app, plus card terms)"],
                      ["L2 One-tap 3-D Secure setup in the app", "Letters and extra apps lose customers between card and first online payment", bm.LEVERS[1]["kpi"], "Medium (app flow)"],
                      ["L3 Push the card to Apple Pay, Google Pay and Click to Pay from the app", "A card already in the wallet becomes the default at the next checkout", bm.LEVERS[2]["kpi"], "Medium (push provisioning with the scheme)"],
                      ["L4 Card on file at PayPal, Amazon and subscriptions", "Online debit in Germany often runs through platforms. The stored card wins repeat payments", bm.LEVERS[3]["kpi"], "Low to medium (campaign and deep links)"],
                      ["L5 Online-ready card as standard for customers aged 18 to 24", "Young customers already hold Visa debit more often and pay online most", bm.LEVERS[4]["kpi"], "Low (product default for new accounts)"],
                  ], "widths": [3.0, 3.6, 2.6, 2.0]},
        "notes": [],
        "source": "Young customers, from the Bundesbank 2025 diary. Almost a third of 18 to 24 year olds own a Visa debit card, and they use internet payment methods for almost 70% of online purchases.",
    })
    S.append({
        "kind": "chart",
        "title": f"For a bank with {bm.INPUTS['customers']:,} customers the levers could add about {pct(base['uplift_vs_baseline'], 0)} more online debit payments, but interchange leaves only about {eur_k(base['net_eur'])} a year",
        "chart": {"type": "vbar", "categories": [lv["id"] for lv in bm.LEVERS], "values": [v / 1e3 for v in lever_vals],
                  "colors": [HIGHLIGHT] * len(lever_vals), "format": "k",
                  "label": "Extra online debit payments per year by lever, base case, thousands (before 20% overlap)"},
        "side_table": {"header": ["Per year", "Low", "Base", "High"],
                       "rows": [
                           ["Extra payments", count(low['payments']), count(base['payments']), count(high['payments'])],
                           ["Uplift on today's use", pct(low['uplift_vs_baseline'], 0), pct(base['uplift_vs_baseline'], 0), pct(high['uplift_vs_baseline'], 0)],
                           ["Extra value", eur_m(low['value_eur']), eur_m(base['value_eur']), eur_m(high['value_eur'])],
                           ["Net contribution", eur_k(low['net_eur']), eur_k(base['net_eur']), eur_k(high['net_eur'])],
                       ]},
        "notes": [
            f"Net = 0.2% interchange minus scheme and processing cost (€0.02 per payment, assumption), the bank's share of fraud and credit card interchange lost where debit replaces the bank's own credit card. About €{base['net_per_payment_eur']:.2f} per extra payment.",
            f"In my view the case rests on engagement, above all on the stored card slot at PayPal, Amazon and in wallets. About {round(base['adopters'], -3):,.0f} customers change how they pay, and after costs the bank keeps about €{base['net_per_adopter_eur']:.2f} a year from each. The cheap levers come first.",
            f"Even the high case of {high['per_customer_after']:.0f} payments per customer a year stays below Austria's {F['at_remote_debit_per_capita_2025']:.0f} per inhabitant. Germany is at {F['de_remote_debit_per_capita_2025']:.0f}.",
        ],
        "source": "Source: the Excel model of this work sample. Adoption and uplift values are hypotheses. Fraud rate 0.091% of value (EBA and ECB 2025 Report on Payment Fraud).",
    })
    S.append({
        "kind": "pilot",
        "title": f"Test the first lever in the 2027 reissue with a randomised pilot of about {round(n_pilot, -2):,} customers per group",
        "boxes": [
            ("Who", "Customers whose card is reissued in the first half of 2027, split at random."),
            ("Control", "Today's process. The card arrives, and online payments work only after the 3-D Secure setup."),
            ("Treatment", "Online payments on at delivery. Nothing else changes, so the result shows this one lever."),
            ("KPI", "Share with an online debit payment within 90 days. Guardrails are fraud, disputes, service calls and credit card use."),
            ("Size", f"To detect a lift from 10% to 13% at 5% significance and 80% power, each group needs {n_pilot:,} customers. About a quarter of cards are reissued each year, so a bank with {bm.INPUTS['customers']:,} customers reissues about {round(reissue_per_month, -3):,.0f} cards a month."),
            ("Decision", "Roll out to the remaining 2027 reissues if the lift is statistically significant and fraud stays inside the bank's limit."),
        ],
        "timeline": [("Weeks 1 to 4", "Set up, legal, terms"), ("Weeks 5 to 8", "Enrol both groups"), ("Weeks 9 to 21", "Observe 90 days"), ("Week 22", "Decision")],
        "source": f"Sample size from a two-sided, two-sample test of proportions. The 10% control rate is an assumption until the bank's own baseline is known. The model's base case expects {bm.LEVERS[0]['adoption']['base']:.0%} of customers with a reissued card to start using it online, and the pilot can detect an effect far below that, down to 3 points.",
    })
    S.append({
        "kind": "two_col",
        "title": "What this does not show yet, and what a bank would need to share",
        "left_title": "Not validated",
        "left": [
            "Lever sizes are hypotheses. No bank data sits behind them.",
            "Public data cannot split girocards with and without an online-capable co-badge.",
            "The acquirer split cannot tell platforms from German shops acquired abroad.",
            "Austria is an analogue, not a forecast.",
            "Scheme cost per payment and the bank's share of fraud are assumptions.",
            "Not yet discussed with bank customers or card managers.",
        ],
        "right_title": "Data requests for a client",
        "right": [
            "Cards by co-badge and by 3-D Secure status",
            "Reissue calendar for 2027",
            "Online debit payments per customer by segment and age",
            "Fraud and dispute rates on online debit",
            "Scheme and processing cost per payment",
            "App users and wallet tokens per card",
        ],
        "network_title": "What a card network could benchmark before a pilot",
        "network_intro": "Some of this needs data across many issuers, which one bank does not have. Before a pilot, a card network could compare issuers that switch online payments on at delivery with those that do not.",
        "network": [
            "Days from card delivery to the first online payment, by issuer peer group",
            "Share of reissued cards with an online payment within 90 days, for issuers with and without online payments on at delivery",
            "Wallet tokens and card-on-file credentials created in the months after a reissue",
        ],
        "source": "",
    })
    S.append({
        "kind": "two_col",
        "title": "Method and sources",
        "left_title": "Method",
        "left": [
            "ECB PCP data from the payer's provider view, meaning card payments by cards issued in each country, split by card type (debit, delayed debit, credit) and by remote versus non-remote, H1 2022 to H2 2025.",
            "Online share = remote debit payments / (remote + non-remote debit payments). Per inhabitant uses Eurostat population on 1 January.",
            "The issuer benchmark covers 23 banks and groups from their own web pages, with quotes and URLs kept in the model.",
            "The bank model multiplies customers, reach, adoption and extra payments per adopter, minus 20% overlap. Economics use the caps in Regulation (EU) 2015/751.",
            "All code, data and tests are in the public repository.",
        ],
        "right_title": "Main sources",
        "right": [
            "ECB Data Portal, PCP and PCN (pulled 17 Dec 2026)",
            "Eurostat tps00001",
            "Deutsche Bundesbank, Monatsbericht Dec 2025; Zahlungsverhalten in Deutschland 2025",
            "EBA and ECB, 2025 Report on Payment Fraud",
            "EURO Kartensysteme; S-Payment; DSGV; EPI; BaFin; Council of the EU",
            "OeNB; Mastercard Austria and Belgium press releases",
        ],
        "source": AUTHOR + " " + INDEPENDENCE,
    })
    return S


if __name__ == "__main__":
    for i, s in enumerate(slides(), 1):
        print(i, s["kind"], "|", s["title"])
        for b in s.get("bullets", []) + s.get("notes", []):
            print("   -", b)
