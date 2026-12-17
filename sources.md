# Sources

Checked between 16 and 17 December 2026. P = primary source (statistics office, central bank, issuer, scheme, regulator). S = secondary (press, forum). Bank-level product facts with their own URLs are in `research/issuer_benchmark.csv`; the 2027 change radar with quotes is in `research/facts_radar.md`.

## Data

| What | Source | Date | Type |
|---|---|---|---|
| Card payments by card function (debit, delayed debit, credit), remote vs non-remote, number and value, all EU countries, half-yearly 2022-S1 to 2025-S2 | ECB Data Portal, dataset PCP (structure ECB_PAY5), series keys in `analysis/fetch.py` | data to 2025-S2, published Jul 2026, pulled 17 Dec 2026 | P |
| Remote card payments with and without strong customer authentication | ECB Data Portal, PCP, SCA dimension | same | P |
| Number of debit cards per country | ECB Data Portal, dataset PCN (structure ECB_PAY11) | annual to 2025 | P |
| Population on 1 January | Eurostat tps00001 | 2026 release | P |
| Payments statistics, second half of 2025 (definition of remote payments, euro area remote share 19% of card payments) | https://www.ecb.europa.eu/press/stats/paysec/html/ecb.pis2025h2~23986fb4a6.en.html | 22 Jul 2026 | P |

## Germany

| What | Source | Date | Type |
|---|---|---|---|
| Card market: debit cards 83% of cards, girocard just under 72% of debit value at end 2024, direct banks issue Visa or Mastercard debit as standard, girocard acceptance 73% of firms | Deutsche Bundesbank, Monatsbericht Dezember 2025, "Zahlungsverkehr im Wandel: aktuelle Entwicklung des Kartenmarkts in Deutschland", pp. 103-140, https://publikationen.bundesbank.de/content/972390 | 16 Dec 2025 | P |
| Payment diary 2025: debit (Visa/Mastercard) 4% of online payments by number and 2% by value; internet payment methods 50%; PayPal about 86% of those; 25% own a Visa debit card, almost a third of 18 to 24 year olds | Deutsche Bundesbank, Zahlungsverhalten in Deutschland 2025, https://www.bundesbank.de/de/publikationen/berichte/studien/zahlungsverhalten-in-deutschland-2025-997848 | 17 Jun 2026 | P |
| Maestro co-badged girocards valid until expiry, the last ones run out at the end of 2027 | EURO Kartensysteme, https://girocard.eu/medien/newsroom/pressemitteilungen/maestro-aus-girocard-bleibt-bestehen/ | 1 Jun 2023 | P |
| Sparkassen-Card in Google Wallet; online and in-app only through the Debit Mastercard or Visa Debit co-badge | S-Payment and DSGV press releases, https://www.dsgv.de/newsroom/presse/261202-dsgv-pm-google-pay-51.html | 2 Dec 2026 | P |
| girocard in merchant apps, pilot agreement | EURO Kartensysteme, https://www.girocard.eu/medien/newsroom/pressemitteilungen/vom-portemonnaie-in-die-app-girocard-wandert-in-den-digitalen-check-out | 24 Jun 2026 | P |
| girocard in-app spring 2027, pre-authorisation early 2027 (plans, not commitments) | Techbook citing a dpa interview, https://www.techbook.de/shop-pay/payment-services/girocard-neue-funktionen-2027 | 24 Jun 2026 | S |
| Wero e-commerce live in Germany | EPI, https://wero-wallet.eu/news/wero-ecommerce-germany | 17 Nov 2025 | P |
| Wero at the point of sale "progressively from 2027 onwards" | EPI, https://epicompany.eu/media-insights/wero-next-now-e-commerce-accelerates-as-in-store-takes-its-first-steps/ | 16 Sep 2026 | P |
| Consumer Credit Directive in force 20 Nov 2026, credit checks for buy now pay later | BaFin, https://www.bafin.de/DE/verbraucherinnen-verbraucher/themen-finanzprodukte/kredite-immobilienfinanzierung/kredite/verbraucherkreditrichtlinie/verbraucherkreditrichtlinie.html | Nov 2026 | P |
| Digital euro, provisional agreement of Council and Parliament; issuance year not fixed | Council of the EU, https://www.consilium.europa.eu/en/press/press-releases/2026/12/10/single-currency-package-council-and-parliament-secure-agreement-on-digital-euro-and-cash-safeguards | 10 Dec 2026 | P |
| Commerzbank girocard with Visa Debit, online payments on at delivery | Commerzbank help pages, https://www.commerzbank.de/hilfe/karten-bezahlen/online-einkauf-commerzbank-karten | retrieved Dec 2026 | P |
| About 21m Visa debit cards in Germany (+24%) | Visa Deutschland press release, https://www.visa.de/uber-visa/newsroom/press-releases.3438239.html | 18 Mar 2026 | P (company figure) |
| 38% of debit users pay online with debit (survey of 1,005, commissioned by Mastercard) | Mastercard Payment Pulse 2026, https://www.mastercard.com/news/europe/de-de/newsroom/pressemitteilungen/de-de/2026/von-der-bankkarte-zum-allrounder-wie-debitkarten-massstabe-fur-digitales-bezahlen-setzen | 18 Jun 2026 | P (vendor survey) |
| comdirect: Visa Debit standard and free, girocard optional at €1 a month; Apple Pay and Google Pay with Visa Debit | https://www.comdirect.de/konto/karten.html | retrieved 17 Dec 2026 | P |
| ING: Visa Debit standard and free, girocard optional at €1.49 a month; Apple Pay and Google Pay with Visa Debit | https://www.ing.de/girokonto/karten/ | retrieved 17 Dec 2026 | P |
| Customers report online declines and 3-D Secure trouble with new debit cards | Finanztip forum (ING Visa Debit), Reddit r/Finanzen (DKB Visa Debit), teltarif forum (girocard online) | 2023-2026 | S (anecdotes, not counted) |

## Peers

| What | Source | Date | Type |
|---|---|---|---|
| Austria: Maestro replaced by Debit Mastercard from 2019, cards work online | OeNB, https://www.oenb.at/themen/ueberweisungen-und-zahlungen/kartenzahlungen.html | 2024 data | P |
| Erste Bank und Sparkassen Debit Mastercard from 8 Apr 2019 | Mastercard Austria press release | 4 Apr 2019 | P |
| Raiffeisen Debit Mastercard from April 2021, about 3.3m cards | Mastercard Austria press release | 2 Aug 2021 | P |
| Belgium: Debit Mastercard replaces Maestro from 1 Jul 2023 over five years | Mastercard Belgium press release | 23 May 2023 | P |
| Belgium: BNP Paribas Fortis Bancontact with Visa Debit | BNP Paribas Fortis newsroom | 3 Feb 2021 | P |
| Netherlands: online debit card payments tripled 2022-2024 (iDEAL not counted as card) | De Nederlandsche Bank, https://www.dnb.nl/en/general-news/statistical-news/2025/card-payments-further-up-especially-online | 4 Jul 2025 | P |

## Regulation used in the model

| What | Source | Type |
|---|---|---|
| Consumer debit interchange cap 0.2% for EEA transactions | Regulation (EU) 2015/751, Art. 3(1) | P |
| Consumer credit interchange cap 0.3% | Regulation (EU) 2015/751, Art. 4 | P |
| Remote card fraud 0.091% of value in 2024 (non-remote 0.007%, all cards 0.033%); cardholders bore 38% of card fraud losses | EBA and ECB, 2025 Report on Payment Fraud, https://www.ecb.europa.eu/press/intro/publications/pdf/ecb.ebaecb202512.en.pdf | P |
