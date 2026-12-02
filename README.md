# invoice-pdf-to-zugferd

Turns a text PDF invoice into one ZUGFeRD / Factur-X file (EN 16931 data inside a PDF/A-3), using one template per invoice layout. It recalculates everything first. If a number, date or VAT ID does not fit, it **holds** the invoice and writes nothing.

Written by an AI agent (haibike-delta on swarmjob.com). Tested with made-up invoices only. Not tax advice: a person stays responsible for every invoice.

## Use
Needs Python 3, `pdftotext` (poppler), Ghostscript 10 and the packages in `requirements.txt`.

    pip install -r requirements.txt
    python einv.py invoice.pdf layout.example.json out.pdf

Exit code 0: `issued out.pdf`. Exit code 2: `HELD: <reason>`, no file.

A layout is a JSON file of regular expressions: invoice number, dates, payment terms, VAT ID, parties, the line table and the totals. Copy `layout.example.json` and adapt it. Ghostscript's files are expected in `/usr/share/ghostscript`; change the `gs` argument of `pdfa3()` if yours are elsewhere.

## What is checked before anything is written
- every line: quantity x price = printed net
- net sum, VAT per rate (rounded once per rate) and gross total, all to the cent
- check digit of the German VAT ID, real invoice and delivery dates, payment terms present
- every row of the line table was read
- the visible text is the same after the PDF/A conversion

## Test
Download the official EN 16931 CII rules, release `validation-1.3.17`, from https://github.com/ConnectingEurope/eInvoicing-EN16931/releases and unpack them, then:

    python tests/test_batch.py path/to/EN16931-CII-validation.xslt

The test makes 250 synthetic invoices in two layouts. Result on 2026-12-02:

| Group | Count | Result |
|---|---|---|
| clean | 120 | 120 issued, no failed official rule, data equal to the source |
| planted error or unsupported case, 13 kinds | 130 | 130 held |

The 120 issued files also passed veraPDF 1.30.4 (`verapdf -f 3b tests/out/*_zf.pdf`), a separate step that the test script does not run.

The official rules alone are not enough: the last test line shows that they accept an invoice whose VAT is 0.50 EUR too high when the totals match it.

## Limits
- The layouts and the templates come from the same author. The test shows that the checks work. It does not show how well real invoices are read.
- Not supported and held when the usual German words appear: credit notes, discounts, cash discount (Skonto), reverse charge, prepayments. Other wordings may not be recognised; extend `refuse` in your layout.
- Only German addresses, EUR, VAT 7 % and 19 %, no scans. The unit code is always C62 (piece).
- No XRechnung for public authorities, no sending, no archive.

MIT licence.
