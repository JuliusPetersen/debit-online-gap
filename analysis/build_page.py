"""Build the static page public/index.html from the same numbers as the deck and the Excel model.

Run: .venv/bin/python analysis/build_page.py
Key numbers carry data-fact attributes; tests/test_page_numbers.py checks them against facts.json.
"""
import json
import pathlib
import re
from collections import Counter
from html import escape

import bank_model as bm
import deck_content as dc
import svg_charts as sc

ROOT = pathlib.Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
F = dc.F
SITE = "https://debit-online-gap.bot-pulse.workers.dev/"
REPO = "https://github.com/JuliusPetersen/debit-online-gap"
LINKEDIN = "https://www.linkedin.com/in/julius-petersen-is"

FORMATS = {
    "pct1": lambda v: f"{v * 100:.1f}%",
    "pct0": lambda v: f"{v * 100:.0f}%",
    "int": lambda v: f"{v:,.0f}",
    "mio": lambda v: f"{v / 1e6:,.0f} million",
    "x1": lambda v: f"{v:.1f}",
}


def fact(key, fmt):
    """A number from facts.json, marked so the test can recompute it."""
    return f'<span data-fact="{key}" data-fmt="{fmt}">{FORMATS[fmt](F[key])}</span>'


def size(path):
    b = (PUBLIC / path).stat().st_size
    return f"{b / 1e6:.1f} MB" if b >= 1e6 else f"{b / 1e3:.0f} KB"


def chart_pair(spec, narrow_kw=None, wide_kw=None):
    wide = sc.from_spec(spec, **(wide_kw or {})).replace('class="chart"', 'class="chart wide"', 1)
    narrow_kw = {"width": 340 if spec["type"] == "hbar" else 360, **(narrow_kw or {})}
    narrow = sc.from_spec(spec, **narrow_kw).replace('class="chart"', 'class="chart narrow"', 1)
    return wide + narrow


def data_table(caption, header, rows, num_cols=()):
    head = "".join(f'<th scope="col"{" class=num" if i in num_cols else ""}>{escape(h)}</th>' for i, h in enumerate(header))
    body = ""
    for r in rows:
        cells = f'<th scope="row">{escape(r[0])}</th>'
        cells += "".join(f'<td{" class=num" if i + 1 in num_cols else ""}>{escape(c)}</td>' for i, c in enumerate(r[1:]))
        body += f"<tr>{cells}</tr>"
    return (f'<details class="data"><summary>Show the numbers</summary><div class="table-scroll"><table>'
            f"<caption>{escape(caption)}</caption><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></details>")


def figure(spec, source, table_html, cls="", **kw):
    return (f'<figure class="{cls}"><div class="panel"><p class="chart-title" aria-hidden="true">{escape(spec["label"])}</p>'
            f"{chart_pair(spec, **kw)}</div>{table_html}<figcaption>{escape(source)}</figcaption></figure>")


def stack_table(header, rows, caption=None, first_is_header=True):
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in header)
    body = ""
    for r in rows:
        cells = ""
        for i, c in enumerate(r):
            if i == 0 and first_is_header:
                cells += f'<th scope="row">{escape(c)}</th>'
            else:
                cells += f'<td data-label="{escape(header[i])}">{escape(c)}</td>'
        body += f"<tr>{cells}</tr>"
    cap = f"<caption>{escape(caption)}</caption>" if caption else ""
    return f'<div class="table-scroll"><table class="stack">{cap}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


STATE = {
    "on": ("on", "Online payments on at delivery"),
    "setup needed": ("setup", "Setup step before the first online payment"),
    "not stated": ("unknown", "Default not stated on the pages checked"),
}
GROUPS = ["Sparkassen", "Cooperative banks", "Private and direct banks"]


def host(url):
    return re.sub(r"^https?://(www\.)?", "", url).split("/")[0]


def issuer_tiles(rows):
    out = []
    for g in GROUPS:
        sel = [r for r in rows if r["group"] == g]
        order = {"on": 0, "setup needed": 1, "not stated": 2}
        sel.sort(key=lambda r: (order[r["online_short"]], r["bank"]))
        out.append(f'<h3 class="group-name">{escape(g)} <span class="count">({len(sel)})</span></h3><ul class="issuers">')
        for r in sel:
            cls, label = STATE[r["online_short"]]
            urls = re.findall(r"https?://[^\s;,)]+", r["sources"])
            seen, parts = Counter(), []
            for u in dict.fromkeys(urls):
                seen[host(u)] += 1
                link_label = host(u) if seen[host(u)] == 1 else f"page {seen[host(u)]}"
                parts.append(f'<a href="{escape(u)}" rel="noopener">{escape(link_label)}</a>')
            links = ", ".join(parts)
            quote = (f'<dt>What the bank says</dt><dd><blockquote lang="de">{escape(r["online_default_quote"])}</blockquote></dd>'
                     if r["online_default_quote"].strip() else "")
            wallets = f'Apple Pay {r["apple_short"]}; Google Pay {r["google_short"]}; Click to Pay {r["ctp_short"]}'
            out.append(
                f'<li><details class="issuer {cls}"><summary><span class="switch" aria-hidden="true"></span>'
                f'<span><span class="bank">{escape(r["bank"])}</span><span class="state">{label}</span></span></summary>'
                f'<div class="body"><dl><dt>Card</dt><dd>{escape(r["card_short"])}</dd>{quote}'
                f'<dt>How online payments get switched on</dt><dd>{escape(r["how_to_enable"])}</dd>'
                f'<dt>Wallets</dt><dd>{escape(wallets)}</dd><dt>Sources</dt><dd>{links}</dd></dl></div></details></li>')
        out.append("</ul>")
    return "".join(out)


def main():
    slides = dc.slides()
    by_kind = {s["title"]: s for s in slides}
    S = {i: s for i, s in enumerate(slides, start=1)}
    rank = dc.ranking()
    t_labels, t_series = dc.trend()
    cp_labels, cp_series, cp = dc.counterpart()
    itable, irows = dc.issuer_summary()
    c_all = Counter(r["online_short"] for r in irows)
    base, low, high = bm.scenario("base"), bm.scenario("low"), bm.scenario("high")
    n_pilot = bm.pilot_sample_size()
    n_countries = len([a for _, _, a in rank if a != "B0"])

    hero_spec = S[3]["chart"]
    rank_table = data_table("Online share of debit card payments by number, H2 2025",
                            ["Country", "Online share"], [[n, dc.pct(v)] for n, v, _ in reversed(rank)], num_cols=(1,))
    trend_table = data_table("Online share of debit card payments by number",
                             ["Half-year"] + [n for n, _, _ in t_series],
                             [[lab] + [dc.pct(s[1][i]) for s in t_series] for i, lab in enumerate(t_labels)], num_cols=(1, 2, 3, 4))
    cp_table = data_table("Online debit payments by German-issued cards, millions per half-year",
                          ["Half-year", "Acquirer in Germany", "Acquirer abroad", "Total"],
                          [[lab, f"{cp_series[0][1][i]:.1f}", f"{cp_series[1][1][i]:.1f}",
                            f"{cp_series[0][1][i] + cp_series[1][1][i]:.1f}"] for i, lab in enumerate(cp_labels)], num_cols=(1, 2, 3))
    lever_spec = S[9]["chart"]
    lever_table = data_table("Extra online debit payments per year by lever, base case, before overlap",
                             ["Lever", "Extra payments"],
                             [[c, f"{v * 1e3:,.0f}"] for c, v in zip(lever_spec["categories"], lever_spec["values"])], num_cols=(1,))

    summary_rows = "".join(
        f'<tr{" class=total" if r[0].startswith("All") else ""}><th scope="row">{escape(r[0])}</th>'
        + "".join(f'<td class="num">{escape(c)}</td>' for c in r[1:]) + "</tr>" for r in itable)
    summary = ('<div class="table-scroll compact"><table><caption>German issuers checked on 16 and 17 December 2026</caption>'
               '<thead><tr><th scope="col">Group</th><th scope="col" class="num">Checked</th><th scope="col" class="num">On at delivery</th>'
               '<th scope="col" class="num">Setup step needed</th><th scope="col" class="num">Not stated</th></tr></thead>'
               f"<tbody>{summary_rows}</tbody></table></div>")

    radar, levers = S[7]["table"], S[8]["table"]
    scen = S[9]["side_table"]
    scen_rows = "".join(f'<tr><th scope="row">{escape(r[0])}</th>' + "".join(f'<td class="num">{escape(c)}</td>' for c in r[1:]) + "</tr>"
                        for r in scen["rows"])
    scen_table = ('<div class="table-scroll compact"><table><caption>One bank with 500,000 customers, per year</caption><thead><tr>'
                  '<th scope="col"></th><th scope="col" class="num">Low</th><th scope="col" class="num">Base</th><th scope="col" class="num">High</th>'
                  f"</tr></thead><tbody>{scen_rows}</tbody></table></div>")
    pilot = S[10]
    limits = S[11]

    dl = {"xlsx": "downloads/debit-online-gap-model.xlsx", "pptx": "downloads/debit-online-gap-deck.pptx",
          "pdf": "downloads/debit-online-gap-deck.pdf"}

    exists_rows = [
        ["Bundesbank, Monatsbericht December 2025", "Describes the German card market and debit growth", "No country comparison of online debit, no issuer view, no actions for a bank"],
        ["Bundesbank payment diary 2025", "Debit chosen directly for 4% of online purchases", "Survey shares only, no country comparison"],
        ["ECB payments statistics, H2 2025", "Euro area remote share of card payments and country tables", "No split of the online share by card type per country"],
        ["De Nederlandsche Bank, July 2025", "Online debit card payments in the Netherlands tripled from 2022 to 2024", "Netherlands only"],
        ["Mastercard Payment Pulse 2026", "38% of debit users say they pay online with debit", "Vendor survey, no issuer or country data"],
        ["EHI Online-Payment 2026", "Shares of payment methods in German online shops", "Merchant view and paywalled"],
        ["Visa Consulting & Analytics Germany", "Offers debit portfolio optimisation as a service", "A service page, no public analysis"],
    ]

    sources = [
        ("ECB Data Portal, datasets PCP and PCN", "https://data.ecb.europa.eu/data/datasets/PCP", "pulled 17 Dec 2026"),
        ("ECB, Payments statistics for the second half of 2025", "https://www.ecb.europa.eu/press/stats/paysec/html/ecb.pis2025h2~23986fb4a6.en.html", "22 Jul 2026"),
        ("Eurostat, population on 1 January (tps00001)", "https://ec.europa.eu/eurostat/databrowser/view/tps00001/default/table", "2026 release"),
        ("Deutsche Bundesbank, Zahlungsverhalten in Deutschland 2025", "https://www.bundesbank.de/de/publikationen/berichte/studien/zahlungsverhalten-in-deutschland-2025-997848", "17 Jun 2026"),
        ("Deutsche Bundesbank, Monatsbericht December 2025, article on the card market", "https://publikationen.bundesbank.de/content/972390", "16 Dec 2025"),
        ("EBA and ECB, 2025 Report on Payment Fraud", "https://www.ecb.europa.eu/press/intro/publications/pdf/ecb.ebaecb202512.en.pdf", "Dec 2025"),
        ("EURO Kartensysteme, Maestro ends and girocard stays", "https://girocard.eu/medien/newsroom/pressemitteilungen/maestro-aus-girocard-bleibt-bestehen/", "1 Jun 2023"),
        ("EURO Kartensysteme, girocard moves into the digital checkout", "https://www.girocard.eu/medien/newsroom/pressemitteilungen/vom-portemonnaie-in-die-app-girocard-wandert-in-den-digitalen-check-out", "24 Jun 2026"),
        ("DSGV, Sparkassen-Card in Google Pay", "https://www.dsgv.de/newsroom/presse/261202-dsgv-pm-google-pay-51.html", "2 Dec 2026"),
        ("Council of the EU, provisional agreement on the digital euro", "https://www.consilium.europa.eu/en/press/press-releases/2026/12/10/single-currency-package-council-and-parliament-secure-agreement-on-digital-euro-and-cash-safeguards", "10 Dec 2026"),
        ("BaFin, Consumer Credit Directive", "https://www.bafin.de/DE/verbraucherinnen-verbraucher/themen-finanzprodukte/kredite-immobilienfinanzierung/kredite/verbraucherkreditrichtlinie/verbraucherkreditrichtlinie.html", "Nov 2026"),
        ("EPI, Wero in e-commerce and at the point of sale", "https://epicompany.eu/media-insights/wero-next-now-e-commerce-accelerates-as-in-store-takes-its-first-steps/", "16 Sep 2026"),
        ("OeNB, card payments in Austria", "https://www.oenb.at/themen/ueberweisungen-und-zahlungen/kartenzahlungen.html", "2024 data"),
        ("De Nederlandsche Bank, card payments further up, especially online", "https://www.dnb.nl/en/general-news/statistical-news/2025/card-payments-further-up-especially-online", "4 Jul 2025"),
        ("Regulation (EU) 2015/751 on interchange fees", "https://eur-lex.europa.eu/eli/reg/2015/751/oj", "Art. 3 and 4"),
        ("Issuer pages for all 23 banks, with the exact URL per fact", f"{REPO}/blob/main/research/issuer_benchmark.csv", "16 and 17 Dec 2026"),
    ]
    src_html = "".join(f'<li><a href="{escape(u)}" rel="noopener">{escape(t)}</a> <span class="when">{escape(w)}</span></li>' for t, u, w in sources)

    title = "Germans rarely pay online with their debit card"
    desc = (f"Only {dc.pct(F['de_online_share_n'])} of German debit card payments are made online, against {dc.pct(F['eu_online_share_n'])} in the EU. "
            "An analysis of ECB data and 23 German banks and banking groups, with a bank model and a pilot design for the 2027 card reissue.")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{escape(title)} | The debit online gap</title>
<meta name="description" content="{escape(desc)}">
<meta name="author" content="Julius Petersen">
<meta property="og:type" content="article">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:url" content="{SITE}">
<meta property="og:image" content="{SITE}og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="assets/site.css">
<link rel="icon" href="data:,">
</head>
<body>
<a class="skip" href="#main">Skip to the analysis</a>
<header class="top"><div class="wrap">
<a class="name" href="#main">The debit online gap</a>
<nav aria-label="Sections"><a href="#short">The answer</a><a href="#barrier">The barrier</a><a href="#bank">The bank case</a><a href="#pilot">The pilot</a><a href="#method">Method</a></nav>
</div></header>

<main id="main" class="wrap">
<h1>{escape(title)}</h1>
<p class="standfirst">Only {fact('de_online_share_n', 'pct1')} of debit card payments by German-issued cards were made online in the second half of 2025, against {fact('eu_online_share_n', 'pct1')} in the EU and {fact('at_online_share_n', 'pct1')} in Austria. One barrier sits in the card itself, and the 2027 card reissue gives German banks a cheap moment to remove it.</p>
<p class="byline">By Julius Petersen, December 2026. An independent work sample built from public data. Not affiliated with, commissioned or endorsed by Visa or any bank named.</p>
<ul class="downloads" aria-label="Downloads">
<li><a class="primary" href="{dl['xlsx']}" download>Excel model <span class="meta">xlsx, {size(dl['xlsx'])}</span></a></li>
<li><a href="{dl['pptx']}" download>Deck in PowerPoint <span class="meta">pptx, {size(dl['pptx'])}</span></a></li>
<li><a href="{dl['pdf']}">Deck as PDF <span class="meta">pdf, {size(dl['pdf'])}</span></a></li>
</ul>
{figure(hero_spec, S[3]["source"], rank_table, cls="hero-figure")}

<section id="short" aria-labelledby="short-h">
<h2 id="short-h">Five points, from the 6.8% share to a pilot in the 2027 reissue</h2>
<ol class="points prose">{"".join(f"<li>{escape(b)}</li>" for b in S[2]["bullets"])}</ol>
</section>

<section aria-labelledby="trend-h">
<h2 id="trend-h">{escape(S[4]["title"])}</h2>
<div class="prose">
<p>German online debit payments rose from {fact('de_remote_debit_n_first', 'mio')} in the first half of 2022 to {fact('de_remote_debit_n', 'mio')} in the second half of 2025. That is {fact('de_remote_debit_growth_x', 'x1')} times as many. Austria had Germany's current share around mid-2022.</p>
<p>Austrian banks began replacing Maestro with Debit Mastercard in April 2019, and Raiffeisen followed in 2021. The new cards worked online from the start. Austria is an analogue here, not a forecast, because its curve also reflects platform growth and habits.</p>
</div>
{figure(S[4]["chart"], S[4]["source"], trend_table, narrow_kw={"every": 2, "right": 120, "height": 340})}
</section>

<section aria-labelledby="cp-h">
<h2 id="cp-h">{escape(S[5]["title"])}</h2>
<div class="prose">
<p>{fact('de_remote_debit_abroad_share_n', 'pct0')} of German online debit payments in the second half of 2025 went to merchants whose acquirer sits outside Germany. That includes platforms, app stores and wallets that settle from other EU countries, but it can also include German shops whose acquirer is based abroad. The data cannot tell the two apart. Payments acquired in Germany have grown {cp[-1]['debit_R_domestic_n'] / cp[0]['debit_R_domestic_n']:.1f} times since the first half of 2022.</p>
<p>At the checkout itself, the Bundesbank payment diary 2025 finds Visa or Mastercard debit in only 4% of online purchases and PayPal and similar methods in 50%. A card behind PayPal counts as PayPal there. Debit is {fact('de_debit_share_of_remote_cards_n', 'pct0')} of German online card payments, against {fact('eu_debit_share_of_remote_cards_n', 'pct0')} in the EU.</p>
</div>
{figure(S[5]["chart"], S[5]["source"], cp_table, narrow_kw={"every": 2, "height": 340})}
</section>

<section id="barrier" aria-labelledby="barrier-h">
<h2 id="barrier-h">One barrier sits in the card. Most issuers that state their default ask for a setup step first</h2>
<div class="prose">
<p>A girocard without a Visa Debit or Debit Mastercard co-badge works only in stores. With the co-badge, the card can pay online. But many banks keep online payments off until the customer registers for 3-D Secure. At the Sparkassen and cooperative banks checked, that means linking the card to the bank's TAN app, S-pushTAN or VR SecureGo plus. Some Sparkassen send a QR code by letter. Sparkassen already drop the registration for pushTAN customers who accept the 3-D Secure terms when they order the card. So the step can move to the card order, which is what lever L1 needs.</p>
<p>I checked the pages of {len(irows)} German banks and banking groups. Of the {c_all['on'] + c_all['setup needed']} whose pages state the default, {c_all['setup needed']} ask for a setup step before the first online payment. Only Commerzbank and Openbank say the card works online from delivery. The other {c_all['not stated']} pages do not say, which is not proof either way. Open a bank's tile below to see its own words and the source.</p>
</div>
{summary}
<ul class="legend" aria-hidden="true">
<li class="on"><span class="switch"></span>On at delivery</li>
<li class="setup"><span class="switch"></span>Setup step needed</li>
<li class="unknown"><span class="switch"></span>Not stated</li>
</ul>
{issuer_tiles(irows)}
<p class="source">Banks' own web pages, checked 16 and 17 December 2026. Quotes stay in German. A bank counts as on only if its page says the card works online without any step. Deutsche Bank enrols cards in 3-D Secure automatically but does not say whether online payments are on, so it counts as not stated. The Sparkassen rows count as setup needed because the step is the default for everyone else. The Sparkassen and cooperative rows include each group's own page and three or four of its institutes.</p>
<div class="prose">
<p>Sparkassen put their card into Google Wallet on 2 December 2026, but online and in-app payments still need the co-badge. Direct banks already give a Visa or Mastercard debit card as standard. They charge extra for a girocard, for example ING €1.49 and comdirect €1 a month.</p>
</div>
</section>

<section aria-labelledby="radar-h">
<h2 id="radar-h">{escape(S[7]["title"])}</h2>
<p class="prose">The last Maestro co-badged girocards expire at the end of 2027, so every one of them will be reissued. The reissue is the moment when a bank decides once how the new card arrives. Five other changes from November 2026 to 2027 also matter for online debit.</p>
{stack_table(radar["header"], radar["rows"])}
<p class="source">{escape(S[7]["source"])}</p>
</section>

<section aria-labelledby="levers-h">
<h2 id="levers-h">{escape(S[8]["title"])}</h2>
<p class="prose">Each lever removes one step between a new card and its first online payment. None of them is proven for a German bank yet, which is why the pilot below comes first.</p>
{stack_table(levers["header"], levers["rows"])}
<p class="source">{escape(S[8]["source"])}</p>
</section>

<section id="bank" aria-labelledby="bank-h">
<h2 id="bank-h">{escape(S[9]["title"])}</h2>
<div class="prose">
<p>In the base case, the five levers could add about <span data-model="base_payments">{round(base['payments'], -3):,.0f}</span> online debit payments a year for a bank with {bm.INPUTS['customers']:,} current account customers. That is about <span data-model="base_uplift">{dc.pct(base['uplift_vs_baseline'], 0)}</span> more than today, with a range of {dc.pct(low['uplift_vs_baseline'], 0)} to {dc.pct(high['uplift_vs_baseline'], 0)}. The figure already takes off 20% for overlap between levers.</p>
<p>The money is small. Interchange is capped at 0.2% of the payment. The bank pays scheme and processing cost and carries its share of fraud. It also loses credit card interchange where debit replaces its own credit card. After these costs, about €{base['net_per_payment_eur']:.2f} stays per extra payment, or <span data-model="base_net">{dc.eur_k(base['net_eur'])}</span> a year. In my view the case rests on engagement, above all on holding the stored card slot at PayPal, Amazon and in wallets. The model puts no value on that. In the base case about {round(base['adopters'], -3):,.0f} customers change how they pay, so after costs the bank keeps about €{base['net_per_adopter_eur']:.2f} a year from each of them. If an active online customer is worth more than that to the bank, engagement matters more than interchange. The cheap levers come first. Even the high case of {high['per_customer_after']:.0f} payments per customer a year stays below Austria's {fact('at_remote_debit_per_capita_2025', 'int')} per inhabitant. Germany as a whole is at {fact('de_remote_debit_per_capita_2025', 'int')}. Customers and inhabitants are not the same base, so this is a rough check.</p>
<p>Every input is in the <a href="{dl['xlsx']}" download>Excel model</a>, in blue on yellow, so a bank can put in its own numbers.</p>
</div>
{figure(lever_spec, S[9]["source"], lever_table, cls="compact", narrow_kw={"height": 260})}
{scen_table}
</section>

<section id="pilot" aria-labelledby="pilot-h">
<h2 id="pilot-h">{escape(pilot["title"])}</h2>
<dl class="pilot">{"".join(f"<div><dt>{escape(h)}</dt><dd>{escape(b)}</dd></div>" for h, b in pilot["boxes"])}</dl>
<ol class="steps" aria-label="Pilot timeline">{"".join(f"<li><b>{escape(a)}</b>{escape(b)}</li>" for a, b in pilot["timeline"])}</ol>
<p class="source">{escape(pilot["source"])}</p>
</section>

<section aria-labelledby="limits-h">
<h2 id="limits-h">{escape(limits["title"])}</h2>
<div class="two">
<div><h3>{escape(limits["left_title"])}</h3><ul>{"".join(f"<li>{escape(x)}</li>" for x in limits["left"])}</ul></div>
<div><h3>{escape(limits["right_title"])}</h3><ul>{"".join(f"<li>{escape(x)}</li>" for x in limits["right"])}</ul></div>
</div>
<h3>{escape(limits["network_title"])}</h3>
<p class="prose">{escape(limits["network_intro"])}</p>
<ul class="prose">{"".join(f"<li>{escape(x)}</li>" for x in limits["network"])}</ul>
</section>

<section aria-labelledby="exists-h">
<h2 id="exists-h">Public sources cover the individual facts, but I found none that combines them</h2>
<p class="prose">I searched for earlier work in English and German, in reports, forums and on GitHub. The individual facts are public. I found no public work that puts the country comparison of online debit, the issuer settings and a costed plan for the 2027 reissue together. Paywalled reports and Visa's own client work may hold similar analyses.</p>
{stack_table(["Source", "What it covers", "What it leaves out"], exists_rows)}
</section>

<section id="method" aria-labelledby="method-h">
<h2 id="method-h">Method and sources</h2>
<div class="prose">
<p>The country data comes from the ECB payment statistics in dataset PCP, seen from the payer's provider. That means card payments by cards issued in each country. They are split by card type into debit, delayed debit and credit, and into remote and non-remote, for every half-year from 2022 to 2025. The ECB counts a payment as remote when it is started over the internet or another distance channel, and I call these online payments. The online share is remote debit payments divided by all debit payments. Per inhabitant figures use Eurostat's population on 1 January. Denmark and Sweden publish no split by card type, so {n_countries} EU countries remain.</p>
<p>The issuer benchmark reads each bank's own pages and keeps the quote and the URL for every fact. The bank model multiplies customers, reach, adoption and extra payments per adopter for each lever, then takes off 20% for overlap. The code, the data and the tests that check the Excel model against the Python model are <a href="{REPO}" rel="noopener">on GitHub</a>.</p>
</div>
<ul class="sources">{src_html}</ul>
</section>
</main>

<footer><div class="wrap">
<p>Julius Petersen, MSc student in Impact Entrepreneurship and Innovation at Nova SBE, Lisbon. <a href="{LINKEDIN}" rel="noopener">LinkedIn</a></p>
<p>An independent work sample from public data, December 2026. Not affiliated with, commissioned or endorsed by Visa or any bank named. Lever sizes are hypotheses, not findings.</p>
</div></footer>
<script src="assets/site.js" defer></script>
</body>
</html>
"""
    (PUBLIC / "index.html").write_text(html)
    print("wrote", PUBLIC / "index.html", f"{len(html) / 1e3:.0f} KB")


if __name__ == "__main__":
    main()
