# The debit online gap

Germans rarely pay online with their debit card. In the second half of 2025, 6.8% of debit card payments by German-issued cards were made online, against 16.4% in the EU and 14.1% in Austria. Germany is second lowest of 25 EU countries with data.

This repository holds the analysis behind that number and a plan for one German bank. The last Maestro co-badged girocards expire at the end of 2027, so every one of them gets reissued. That is a cheap moment to make the new card work online from day one.

Live page: https://debit-online-gap.bot-pulse.workers.dev/

An independent work sample by Julius Petersen, December 2026, built from public data only. Not affiliated with, commissioned or endorsed by Visa or any bank named.

## What is in it

| Output | File |
|---|---|
| Page with the full story, charts and the issuer benchmark | `public/index.html` |
| Excel model for one bank, with inputs in blue on yellow, scenarios, pilot size, country data and checks | `public/downloads/debit-online-gap-model.xlsx` |
| Deck with native, editable charts | `public/downloads/debit-online-gap-deck.pptx` |
| The same deck as PDF | `public/downloads/debit-online-gap-deck.pdf` |
| Benchmark of 23 German banks and banking groups, with the quote and URL for every fact | `research/issuer_benchmark.csv` |
| Sources with dates | `sources.md` |

## Findings

1. Germany's online share of debit card payments is 6.8% by number and 9.7% by value, both second lowest in the EU.
2. Online debit use has tripled since the first half of 2022. Germany now stands where Austria stood in mid-2022, about three years after Austria began replacing Maestro with Debit Mastercard.
3. 68% of German online debit payments go to merchants whose acquirer sits abroad. That includes platforms and German shops acquired from abroad, and the data cannot tell them apart. The Bundesbank payment diary finds debit chosen directly in only 4% of online purchases.
4. Of the 12 issuers whose pages state the default, 10 ask for a setup step before the first online payment. Commerzbank and Openbank say the card works online from delivery.
5. Five levers could lift one bank's online debit payments by about 19% in the base case (5% to 40%). With interchange capped at 0.2%, that is worth only about €32,000 a year net for a bank with 500,000 customers, so in my view the case rests on engagement and on the stored card slot. A randomised pilot needs 1,774 customers per group.

The lever sizes are hypotheses. No bank data sits behind them.

## How to run it

Python 3.9 or newer with the packages in `requirements.txt`.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cd analysis
../.venv/bin/python fetch.py          # ECB and Eurostat downloads into data/raw (cached)
../.venv/bin/python model.py          # indicators and data/derived/facts.json
../.venv/bin/python build_workbook.py # Excel model
../.venv/bin/python build_deck.py     # PowerPoint
../.venv/bin/python build_slides_html.py  # PDF, needs Google Chrome
../.venv/bin/python build_page.py     # public/index.html
cd .. && .venv/bin/python -m pytest -q tests
```

The tests recalculate every formula in the Excel model and compare it with the Python model, and they check that the numbers in the deck and on the page match the data.

## Data

- ECB Data Portal, dataset PCP: card payments by cards issued in each country, split by card type (debit, delayed debit, credit) and by remote and non-remote, half-yearly from 2022 to 2025. Series keys are in `analysis/fetch.py`.
- ECB Data Portal, dataset PCN: number of debit cards.
- Eurostat tps00001: population on 1 January.
- Deutsche Bundesbank: Monatsbericht December 2025 and the payment diary Zahlungsverhalten in Deutschland 2025.
- EBA and ECB, 2025 Report on Payment Fraud, for the remote card fraud rate.
- Banks' own web pages for the issuer benchmark, checked on 16 and 17 December 2026.

Denmark and Sweden publish no split by card type, so they are not in the comparison.

## Limits

- Public data cannot split girocards with and without an online-capable co-badge.
- The acquirer split cannot tell platforms from German shops acquired abroad.
- Austria is an analogue, not a forecast.
- Scheme cost per payment and the bank's share of fraud are assumptions.
- Not yet discussed with bank customers or card managers.
