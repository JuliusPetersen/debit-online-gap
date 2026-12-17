"""Download the public ECB and Eurostat series this analysis uses and cache them in data/raw/.

Run: .venv/bin/python analysis/fetch.py            (uses cache if present)
     .venv/bin/python analysis/fetch.py --refresh  (downloads again)

Every file gets a sidecar .meta.json with the URL and the download time, so each
number on the page can be traced to the exact request.
"""
import datetime as dt
import json
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
ECB = "https://data-api.ecb.europa.eu/service/data/"
UA = {"User-Agent": "debit-online-gap/1.0 (research script)"}

# Key order of the ECB PCP dataset (structure ECB_PAY5):
# FREQ.REF_AREA.COUNT_AREA.TRMNL_LCTN.TYP_TRNSCTN.RL_TRNSCTN.INTTN_CHNNL.RMT_INTTN.
# PYMNT_SCHM.CRD_FNCTN.SCA.FRD_TYP.TRANSFORMATION.UNIT_MEASURE
SERIES = {
    # Card payments by cards issued in each country (payer's PSP view), split by
    # remote / non-remote and by card function (11 debit, 12 delayed debit, 13 credit).
    "pcp_function_channel.csv": ECB + "PCP/H..W0.W0.CP0.1.2000.R+NR.PCS_ALL.11+12+13._X._Z.N.PN+EUR?format=csvdata",
    # Germany only: same split by counterpart area (W2 domestic, W1 rest of the world).
    "pcp_de_counterpart.csv": ECB + "PCP/H.DE.W2+W1.W0.CP0.1.2000.R+NR.PCS_ALL.11+12+13._X._Z.N.PN+EUR?format=csvdata",
    # Remote card payments (all functions) with and without strong customer authentication.
    "pcp_sca_remote.csv": ECB + "PCP/H..W0.W0.CP0.1.2000.R.PCS_ALL._Z.100+200+208+209._Z.N.PN?format=csvdata",
    # Number of debit cards issued per country (structure ECB_PAY11: FREQ.REF_AREA.PYMNT_SCHM.CRD_FNCTN.UNIT_MEASURE).
    "pcn_debit_cards.csv": ECB + "PCN/A..PCS_ALL.11.PN+PN_R_POP?format=csvdata",
}
EUROSTAT_POP = (
    "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/tps00001?format=JSON&lang=EN"
)


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        if r.status != 200:
            raise RuntimeError(f"{url} returned HTTP {r.status}")
        return r.read()


def fetch(name: str, url: str, refresh: bool) -> None:
    path = RAW / name
    if path.exists() and not refresh:
        print(f"cached  {name}")
        return
    body = get(url)
    if len(body) < 200:
        raise RuntimeError(f"{name}: response too short, check the series key: {body[:200]!r}")
    path.write_bytes(body)
    meta = {"url": url, "downloaded_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "bytes": len(body)}
    path.with_suffix(path.suffix + ".meta.json").write_text(json.dumps(meta, indent=2))
    print(f"fetched {name} ({len(body):,} bytes)")


def main() -> None:
    refresh = "--refresh" in sys.argv
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in SERIES.items():
        fetch(name, url, refresh)
    fetch("eurostat_population.json", EUROSTAT_POP, refresh)


if __name__ == "__main__":
    main()
