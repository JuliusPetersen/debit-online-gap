"""Indicators on how often debit cards are used online, per EU country, from ECB payment statistics.

Run: .venv/bin/python analysis/model.py
Writes data/derived/indicators.csv, data/derived/de_counterpart.csv, data/derived/sca_remote.csv
and data/derived/facts.json (every number the page, deck and workbook quote).

Definitions (ECB PCP dataset, payer's PSP view, cards issued by PSPs resident in the country):
- remote: payment initiated over the internet or another distance channel (e-commerce, in-app,
  card on file, merchant-initiated). non-remote: initiated at a physical terminal.
- online share of debit = remote debit payments / all debit payments, by number (count) or value.
- card function 11 = debit, 12 = delayed debit (charge card), 13 = credit.
"""
import csv
import json
import pathlib
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "derived"

EU27 = ["AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE",
        "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"]
AGGREGATES = {"B0": "EU", "U2": "Euro area"}
FUNCTIONS = {"11": "debit", "12": "delayed_debit", "13": "credit"}
LATEST = "2025-S2"
FIRST = "2022-S1"
PEER = "AT"
HOME = "DE"
# Consumer debit interchange cap for EEA transactions, Regulation (EU) 2015/751 Art. 3(1).
IFR_DEBIT_CAP = 0.002


def read_pcp(name):
    """Return {(area, ...dims): {period: value}} with values in units (not millions)."""
    series = defaultdict(dict)
    with open(RAW / name, newline="") as f:
        for r in csv.DictReader(f):
            if not r["OBS_VALUE"]:
                continue
            mult = 10 ** int(r["UNIT_MULT"] or 0)
            key = (r["REF_AREA"], r["COUNT_AREA"], r["RMT_INTTN"], r["CRD_FNCTN"], r["SCA"], r["UNIT_MEASURE"])
            series[key][r["TIME_PERIOD"]] = float(r["OBS_VALUE"]) * mult
    return series


def population():
    """Population on 1 January per country and year from Eurostat tps00001."""
    d = json.loads((RAW / "eurostat_population.json").read_text())
    geo = d["dimension"]["geo"]["category"]["index"]
    time = d["dimension"]["time"]["category"]["index"]
    n_time = len(time)
    pop = {}
    for g, gi in geo.items():
        for t, ti in time.items():
            v = d["value"].get(str(gi * n_time + ti))
            if v is not None:
                pop[(g, int(t))] = float(v)
    return pop


def build_indicators():
    s = read_pcp("pcp_function_channel.csv")
    pop = population()
    areas = sorted({k[0] for k in s})
    periods = sorted({p for v in s.values() for p in v})
    rows = []
    for a in areas:
        for p in periods:
            row = {"area": a, "period": p}
            for code, fn in FUNCTIONS.items():
                for ch in ("R", "NR"):
                    row[f"{fn}_{ch}_n"] = s.get((a, "W0", ch, code, "_X", "PN"), {}).get(p)
                    row[f"{fn}_{ch}_eur"] = s.get((a, "W0", ch, code, "_X", "EUR"), {}).get(p)
            dr, dn = row["debit_R_n"], row["debit_NR_n"]
            if dr is None or dn is None or dr + dn == 0:
                continue
            row["online_share_n"] = dr / (dr + dn)
            vr, vn = row["debit_R_eur"], row["debit_NR_eur"]
            row["online_share_eur"] = vr / (vr + vn) if vr is not None and vn else None
            remote_all = sum(row[f"{fn}_R_n"] or 0 for fn in FUNCTIONS.values())
            row["debit_share_of_remote_cards_n"] = dr / remote_all if remote_all else None
            row["remote_debit_ticket_eur"] = vr / dr if vr and dr else None
            year = int(p[:4])
            geo = {"B0": "EU27_2020", "U2": "EA20", "GR": "EL"}.get(a, a)  # Eurostat writes Greece as EL
            if (geo, year) in pop:
                row["population"] = pop[(geo, year)]
                row["remote_debit_per_capita_halfyear"] = dr / pop[(geo, year)]
            rows.append(row)
    return rows, periods


def years_behind(rows, home=HOME, peer=PEER, period=LATEST):
    """When did the peer last have the home country's current online share? Linear interpolation
    between half-years. Returns (peer period as decimal year, years behind)."""
    home_share = next(r["online_share_n"] for r in rows if r["area"] == home and r["period"] == period)
    peer_rows = sorted((r for r in rows if r["area"] == peer), key=lambda r: r["period"])

    def t(p):
        return int(p[:4]) + (0.0 if p.endswith("S1") else 0.5)

    for a, b in zip(peer_rows, peer_rows[1:]):
        if a["online_share_n"] <= home_share <= b["online_share_n"]:
            frac = (home_share - a["online_share_n"]) / (b["online_share_n"] - a["online_share_n"])
            when = t(a["period"]) + 0.5 * frac
            return when, t(period) - when
    if home_share < peer_rows[0]["online_share_n"]:
        return None, None  # peer was already above the home share when the data start
    return None, 0.0


def headroom(rows, target_share, home=HOME, period=LATEST):
    """Extra remote debit payments per half-year if the home country's online share reached
    target_share with in-store debit payments unchanged."""
    r = next(x for x in rows if x["area"] == home and x["period"] == period)
    remote_target = target_share / (1 - target_share) * r["debit_NR_n"]
    extra_n = remote_target - r["debit_R_n"]
    extra_eur = extra_n * r["remote_debit_ticket_eur"]
    return {"remote_target_n": remote_target, "extra_n": extra_n, "extra_eur": extra_eur,
            "extra_interchange_eur_at_cap": extra_eur * IFR_DEBIT_CAP}


def de_counterpart():
    s = read_pcp("pcp_de_counterpart.csv")
    periods = sorted({p for v in s.values() for p in v})
    out = []
    for p in periods:
        row = {"period": p}
        for code, fn in FUNCTIONS.items():
            for area, label in (("W2", "domestic"), ("W1", "abroad")):
                row[f"{fn}_R_{label}_n"] = s.get(("DE", area, "R", code, "_X", "PN"), {}).get(p)
                row[f"{fn}_R_{label}_eur"] = s.get(("DE", area, "R", code, "_X", "EUR"), {}).get(p)
        d, a = row["debit_R_domestic_n"], row["debit_R_abroad_n"]
        if d is not None and a is not None and d + a:
            row["debit_remote_abroad_share_n"] = a / (d + a)
        out.append(row)
    return out


def sca_remote():
    s = read_pcp("pcp_sca_remote.csv")
    areas = sorted({k[0] for k in s})
    out = []
    for a in areas:
        for p in sorted({p for k, v in s.items() if k[0] == a for p in v}):
            sca = s.get((a, "W0", "R", "_Z", "100", "PN"), {}).get(p)
            non = s.get((a, "W0", "R", "_Z", "200", "PN"), {}).get(p)
            tra = s.get((a, "W0", "R", "_Z", "208", "PN"), {}).get(p)
            mit = s.get((a, "W0", "R", "_Z", "209", "PN"), {}).get(p)
            if sca is None or non is None or sca + non == 0:
                continue
            out.append({"area": a, "period": p, "sca_share": sca / (sca + non),
                        "tra_share": tra / (sca + non) if tra is not None else None,
                        "mit_share": mit / (sca + non) if mit is not None else None})
    return out


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def annual_per_capita(rows, area, year=2025):
    """Remote debit payments per inhabitant in a calendar year (S1 + S2) / population on 1 January."""
    hs = [r for r in rows if r["area"] == area and r["period"].startswith(str(year))]
    if len(hs) != 2 or any(r.get("population") is None for r in hs):
        return None
    return sum(r["debit_R_n"] for r in hs) / hs[0]["population"]


def facts(rows, periods, cp, sca):
    def get(a, p=LATEST):
        return next(r for r in rows if r["area"] == a and r["period"] == p)

    de, at, eu, de0, at0 = get("DE"), get("AT"), get("B0"), get("DE", FIRST), get("AT", FIRST)
    ranking = sorted((r for r in rows if r["period"] == LATEST and r["area"] in EU27),
                     key=lambda r: r["online_share_n"])
    when, behind = years_behind(rows)
    cp_latest = next(r for r in cp if r["period"] == LATEST)
    cp_prev = next(r for r in cp if r["period"] == "2024-S2")
    sca_de = next((r for r in sca if r["area"] == "DE" and r["period"] == LATEST), None)
    sca_at = next((r for r in sca if r["area"] == "AT" and r["period"] == LATEST), None)
    return {
        "latest_period": LATEST,
        "first_period": FIRST,
        "de_online_share_n": de["online_share_n"],
        "de_online_share_eur": de["online_share_eur"],
        "at_online_share_n": at["online_share_n"],
        "eu_online_share_n": eu["online_share_n"],
        "de_online_share_n_first": de0["online_share_n"],
        "at_online_share_n_first": at0["online_share_n"],
        "de_remote_debit_n": de["debit_R_n"],
        "de_remote_debit_n_first": de0["debit_R_n"],
        "de_remote_debit_growth_x": de["debit_R_n"] / de0["debit_R_n"],
        "de_remote_debit_eur": de["debit_R_eur"],
        "de_nonremote_debit_n": de["debit_NR_n"],
        "de_remote_delayed_debit_n": de["delayed_debit_R_n"],
        "de_remote_credit_n": de["credit_R_n"],
        "de_debit_share_of_remote_cards_n": de["debit_share_of_remote_cards_n"],
        "eu_debit_share_of_remote_cards_n": eu["debit_share_of_remote_cards_n"],
        "de_remote_debit_ticket_eur": de["remote_debit_ticket_eur"],
        "de_remote_debit_per_capita_halfyear": de.get("remote_debit_per_capita_halfyear"),
        "at_remote_debit_per_capita_halfyear": at.get("remote_debit_per_capita_halfyear"),
        "de_remote_debit_per_capita_2025": annual_per_capita(rows, "DE"),
        "at_remote_debit_per_capita_2025": annual_per_capita(rows, "AT"),
        "eu_remote_debit_per_capita_2025": annual_per_capita(rows, "B0"),
        "de_remote_debit_n_2025": sum(r["debit_R_n"] for r in rows if r["area"] == "DE" and r["period"].startswith("2025")),
        "de_rank_from_bottom_eu27": [r["area"] for r in ranking].index("DE") + 1,
        "eu27_countries_ranked": len(ranking),
        "lowest_eu27": ranking[0]["area"],
        "lowest_eu27_share_n": ranking[0]["online_share_n"],
        "at_period_matching_de_share": when,
        "de_years_behind_at": behind,
        "headroom_at_level": headroom(rows, at["online_share_n"]),
        "headroom_eu_level": headroom(rows, eu["online_share_n"]),
        "de_remote_debit_abroad_share_n": cp_latest["debit_remote_abroad_share_n"],
        "de_remote_debit_domestic_n": cp_latest["debit_R_domestic_n"],
        "de_remote_debit_domestic_n_prev_year": cp_prev["debit_R_domestic_n"],
        "de_remote_debit_abroad_n": cp_latest["debit_R_abroad_n"],
        "de_remote_debit_abroad_n_prev_year": cp_prev["debit_R_abroad_n"],
        "de_remote_sca_share": sca_de["sca_share"] if sca_de else None,
        "at_remote_sca_share": sca_at["sca_share"] if sca_at else None,
        "ifr_debit_cap": IFR_DEBIT_CAP,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, periods = build_indicators()
    cp = de_counterpart()
    sca = sca_remote()
    write_csv(OUT / "indicators.csv", rows)
    write_csv(OUT / "de_counterpart.csv", cp)
    write_csv(OUT / "sca_remote.csv", sca)
    f = facts(rows, periods, cp, sca)
    (OUT / "facts.json").write_text(json.dumps(f, indent=2))
    for k, v in f.items():
        print(k, v)


if __name__ == "__main__":
    main()
