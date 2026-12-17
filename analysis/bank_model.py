"""Illustrative bank model: what five levers could add to online debit use at one German bank.

The same assumptions feed the Excel workbook (as editable inputs with live formulas), the deck
and the page. tests/test_workbook.py recomputes the workbook with the `formulas` package and
checks it against this file, so the three outputs cannot drift apart.

Every lever value is a hypothesis to test in a pilot, not a finding.
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
FACTS = json.loads((ROOT / "data" / "derived" / "facts.json").read_text())

SCENARIOS = ("low", "base", "high")

INPUTS = {
    "customers": 500_000,  # illustrative bank: current-account customers with a debit card
    "baseline_per_customer": FACTS["de_remote_debit_per_capita_2025"],  # German average per inhabitant, 2025
    "ticket_eur": FACTS["de_remote_debit_ticket_eur"],  # average remote debit payment, Germany H2 2025
    "interchange": 0.002,  # EEA consumer debit cap, Regulation (EU) 2015/751
    "scheme_cost_per_payment_eur": 0.02,  # assumption: scheme and processing fees per payment
    "fraud_rate": 0.00091,  # remote card fraud, share of value, EEA 2024 (EBA/ECB 2025 report)
    "fraud_share_bank": 0.5,  # assumption: share of fraud losses the issuing bank carries
    "substitution_share": 0.15,  # assumption: share of new debit value that replaces the bank's own credit card
    "credit_interchange": 0.003,  # EEA consumer credit cap, Regulation (EU) 2015/751
    "overlap_haircut": 0.2,  # assumption: customers reached by more than one lever
    "ceiling_per_customer": FACTS["at_remote_debit_per_capita_2025"],  # Austria 2025, sanity ceiling
}

# reach: share of all customers the lever can touch; adoption: share of those who become (more)
# active online debit users; uplift: extra remote debit payments per adopter per year.
LEVERS = [
    {
        "id": "L1",
        "name": "Online payments on at delivery for every reissued card",
        "who": "Customers who get a new card in 2027 (cards run about 4 years, so about a quarter per year; the last Maestro co-badges expire end 2027)",
        "reach": 0.25,
        "adoption": {"low": 0.10, "base": 0.20, "high": 0.30},
        "uplift": {"low": 6, "base": 10, "high": 14},
        "kpi": "Share of reissued cards with a remote payment within 90 days",
    },
    {
        "id": "L2",
        "name": "One-tap 3-D Secure setup in the banking app",
        "who": "Customers with an online-capable card who never registered it for 3-D Secure (share unknown, data request)",
        "reach": 0.30,
        "adoption": {"low": 0.10, "base": 0.20, "high": 0.30},
        "uplift": {"low": 6, "base": 10, "high": 14},
        "kpi": "Registration rate and first remote payment within 30 days",
    },
    {
        "id": "L3",
        "name": "Push the card to Apple Pay, Google Pay and Click to Pay from the app",
        "who": "App users with an online-capable card",
        "reach": 0.50,
        "adoption": {"low": 0.05, "base": 0.10, "high": 0.15},
        "uplift": {"low": 4, "base": 8, "high": 12},
        "kpi": "Tokens provisioned, and in-app and online payments per token",
    },
    {
        "id": "L4",
        "name": "Card on file: prompt to make the debit card the payment method at PayPal, Amazon and subscriptions",
        "who": "Customers with an online-capable card who shop online",
        "reach": 0.50,
        "adoption": {"low": 0.03, "base": 0.06, "high": 0.10},
        "uplift": {"low": 6, "base": 12, "high": 18},
        "kpi": "Card-on-file tokens created and recurring remote payments",
    },
    {
        "id": "L5",
        "name": "Young customers: online-ready debit card as standard, with an onboarding journey",
        "who": "Customers aged 18 to 24 (about 8% of a typical customer base, assumption)",
        "reach": 0.08,
        "adoption": {"low": 0.20, "base": 0.35, "high": 0.50},
        "uplift": {"low": 8, "base": 12, "high": 16},
        "kpi": "Monthly active online debit users aged 18 to 24",
    },
]

PILOT = {"p_control": 0.10, "lift_pp": 0.03, "alpha_z": 1.959964, "power_z": 0.841621}


def lever_payments(lever, scenario, customers=INPUTS["customers"]):
    return customers * lever["reach"] * lever["adoption"][scenario] * lever["uplift"][scenario]


def scenario(s, inp=INPUTS):
    gross = sum(lever_payments(l, s, inp["customers"]) for l in LEVERS)
    payments = gross * (1 - inp["overlap_haircut"])
    value = payments * inp["ticket_eur"]
    interchange = value * inp["interchange"]
    scheme = payments * inp["scheme_cost_per_payment_eur"]
    fraud = value * inp["fraud_rate"] * inp["fraud_share_bank"]
    lost_credit = value * inp["substitution_share"] * inp["credit_interchange"]
    net = interchange - scheme - fraud - lost_credit
    per_customer_after = inp["baseline_per_customer"] + payments / inp["customers"]
    adopters = sum(inp["customers"] * l["reach"] * l["adoption"][s] for l in LEVERS) * (1 - inp["overlap_haircut"])
    return {
        "gross_payments": gross,
        "payments": payments,
        "value_eur": value,
        "interchange_eur": interchange,
        "scheme_cost_eur": scheme,
        "fraud_cost_eur": fraud,
        "lost_credit_interchange_eur": lost_credit,
        "net_eur": net,
        "net_per_payment_eur": net / payments,
        "adopters": adopters,
        "net_per_adopter_eur": net / adopters,
        "baseline_payments": inp["baseline_per_customer"] * inp["customers"],
        "uplift_vs_baseline": payments / (inp["baseline_per_customer"] * inp["customers"]),
        "per_customer_after": per_customer_after,
        "below_ceiling": per_customer_after <= inp["ceiling_per_customer"],
    }


def pilot_sample_size(p=PILOT):
    """Customers per arm to detect a lift from p_control to p_control + lift_pp (two-sided 5%, power 80%)."""
    p1, p2 = p["p_control"], p["p_control"] + p["lift_pp"]
    pbar = (p1 + p2) / 2
    num = (p["alpha_z"] * math.sqrt(2 * pbar * (1 - pbar)) + p["power_z"] * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(num / (p2 - p1) ** 2)


def results():
    return {s: scenario(s) for s in SCENARIOS} | {"pilot_n_per_arm": pilot_sample_size()}


if __name__ == "__main__":
    for k, v in results().items():
        print(k, v)
