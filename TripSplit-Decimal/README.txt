TRIPSPLIT — DECIMAL & MULTI-CURRENCY EDITION
==========================================

RUN THE WEBSITE
1. Extract the ZIP to a normal folder.
2. Open index.html in a modern JavaScript-enabled browser (Chrome recommended).
3. Click Load sample trip or add participants yourself.
4. No network, backend, API key or external library is required. Do not use the ChatGPT preview or ZIP preview as a browser.

FEATURES
- Existing registration, editing, deletion, beneficiary selection, equal/weighted/percentage splits, analytics, search and filtering, report preview and CSV export.
- Base currency INR; supports INR, USD, EUR, GBP, AED, SGD, AUD, CAD, JPY.
- Enter a manually sourced exchange rate under Exchange rates for the exact date of each foreign-currency expense, in INR per one currency unit. There is no live exchange-rate API. INR is always 1. Sample rates are illustrative, not actual market data. Rates use up to 8 decimal places; JPY requires whole yen, other supported currencies up to 2 decimals. Existing expenses retain their original rate snapshot even when the rate table changes or is deleted; edits on the same currency/date retain the snapshot. To change the snapshot on an existing entry, delete and recreate it with the desired rate. Do not delete a real expense unless intending to replace its record.
- Click + Add expense, select currency, date, payer, beneficiaries and split method. Preview the converted INR amount and exact shares before saving.
- Click Record payment on a suggested transfer to prefill the payment form. Change the amount for a partial payment, then press Record payment under the form to save it. Payments are in INR, actual transferred amounts only. A payment cannot exceed the current debtor or creditor's balance. Partial and full payments are real ledger records, preserved after expense edits. Removing a payment record does not reverse a real money transfer. Editing historical expenses may cause net balances to reverse; review the updated plan. No money is transferred by the app.
- The comparison panel shows greedy transfers, exact minimum and the gap. Exact runs for up to 10 nonzero balances, otherwise the application uses greedy. Select the desired plan to view it. Click Load optimizer example for a guaranteed 4 versus 3 case. Sample/optimizer buttons replace current data only after confirmation.
- CSV and PDF preview include original currencies, rates, conversions, shares, payment history, comparison and both plans. PDF uses browser Print / Save PDF.
- Local storage is attempted; session-only fallback is displayed if unavailable. This edition uses a new storage key and does not automatically import old trip data or previous payment marks. Retain/export old records before moving to this edition.
- The previously requested admin/participant portals, approval workflow, dark mode, backup/restore, participant dashboard, activity timeline, undo/redo, budget and multiple trips are NOT included. They remain reserved for a later authorized update.

MATHEMATICAL GUARANTEES
See PROOF.txt for a complete proof of exact reconciliation and optimal transaction count.
The custom Decimal implementation stores signed BigInt coefficients and decimal scales. Financial parsing, rate conversion, rounding, ledger arithmetic and comparison avoid binary floating-point. Exact integer quotient/remainder operations implement rational share allocation without approximating repeating decimals. JSON stores exact decimal strings. Ordinary JavaScript numbers are used only for non-financial indices, counts and IDs.

TESTS
- node test_logic.cjs (Node.js required for tests only)
- python test_app.py (Python Playwright + Chromium required for tests only; CHROMIUM_PATH may override /usr/bin/chromium)
- TRIPSPLIT_FILE=1 python test_app.py additionally exercises local-file navigation and reload where the browser permits it.
- See test-results.txt and browser-test-results.txt for actual results. In the managed testing environment, direct file URL navigation was blocked by administrator policy, so the browser tests use embedded Chromium with the exact HTML content. Firefox/Safari, persistent local-file storage and native print dialogs were not independently verified.
