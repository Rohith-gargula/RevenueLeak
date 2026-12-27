# Technical methodology

## Scope and normalization

The UCI Online Retail workbook contains 541,909 historical retail lines (December 2010–December 2011). Analysis uses January 1–November 30, 2011, eleven complete calendar months, avoiding a partial December 2011 endpoint and keeping 2011 cohorts consistent. The source is not an actual settlement ledger.

Python reads the source XLSX and applies mutually exclusive row dispositions. It retains standard six-digit sale invoice identifiers with positive quantities and C-prefixed credit invoices with negative quantities, a positive unit price, nonzero line value and a country. A valid date and integer quantity are required. Duplicate-looking line records are not automatically deleted, because the dataset lacks a unique line ID and identical items can be legitimate. Product descriptions and customer identifiers are omitted. If an invoice has multiple date/country keys, the entire eligible group is excluded and counted separately. No such conflicting group occurred. Financial calculations use quantity × unit price converted to integer pence using decimal half-up rounding at line level. Aggregation produces one invoice/credit group per invoice ID. The reference hash and control totals are verified before replay.

## Settlement simulation

Actual bank, refund and settlement records are absent. A deterministic SHA-256 ordering of historical invoice IDs selects cases from eligible invoice groups (absolute value at least £5, with enough time before the cutoff). Each invoice is assigned a fictional signed payment after two calendar days, with explicit alterations to selected invoices. Eight scenario types have ten injected exceptions each; four orphan entries are also created, and 20 valid split payments act as negative controls. Historical source rows are never modified. The close cutoff is 30 November 2011. Future standard settlements remain in the synthetic ledger but are excluded from the as-of reconciliation.

## SQL design

- invoice: one row per actual invoice/credit group.
- settlement: one row per simulated payment event; entry ID is unique, payment reference may repeat; the schema requires is_simulated=1.
- close_policy: close date and calendar-day settlement assumption.
- v_payment_by_invoice: preaggregate the posted-to-date settlement events, preserving entry/reference counts.
- v_recon_base: invoice-side left join plus payment-side anti-join retains both missing receipts and orphan events.
- v_reconciliation: case classification, signed gap, exception indicator, adverse and excess cash measures.
- v_monthly: cohort-month aggregation. Orphans use posting month; they have no real invoice value and a distinct unknown geography.
- SQL analyst queries use CTEs and window functions for ranked exception review and month-on-month actual invoice value.

## Sign convention

A sale is a positive expected inflow; a credit is a negative expected outflow. Signed gap = expected invoice pence minus posted simulated settlement pence. For flagged exception cases:
- positive gap: adverse cash variance (potential missing cash or excessive outflow in the simulation);
- negative gap: excess cash relative to expected, possibly unmade refunds or overcollection (not profit);
- zero gap: timing-only case if late.

Not-yet-due items have a signed gap but are excluded from exception cash measures. A late fully settled item has a zero gap but remains a timing exception. Duplicate reference cases take precedence over amount-based labels. A clean one-to-many split has two distinct references and reconciles normally.

Bridge identity:
Net invoice value - simulated posted cash = adverse gap - excess cash gap + pending signed gap.

The identity is verified at monthly and global level, in integer pence. The Excel model converts to GBP and independently reconciles the release's SQL controls. Do not equate signed or adverse gaps with proven loss.

## Release limitations

- Historical invoice values are a signed transaction proxy, not a financial statement, collection history, revenue recognition calculation or proven cash loss.
- The controlled ledger is synthetic. The 84/84 result is case-specific verification, not real-world precision, recall or detection of actual fraud.
- The assumed settlement policy is a simple two-calendar-day lag, not an actual bank agreement. Real payment reconciliation needs processors, merchant fees, chargebacks, partial payments, taxes, FX, bank calendars, credit-note linkage and independently sourced settlement records.
- Duplicate references in this exercise are purposefully introduced; in production a repeated reference requires source validation, not automatic write-off.
- The Excel workbook is a formula-based snapshot matching this exact release; change the priority threshold to reclassify the queue. Refresh/rebuild inputs and the table for any new dataset.
- SQLite is local; no claim of production orchestration, real-time monitoring or deployed commercial recovery.
- The native Power BI report is built on Windows using the typed CSV model and DAX measures. Ten checks covering fact grain, country keys, invoice/line counts, simulated financial measures and bridge balance matched Python/SQL results in Desktop. The report design uses native PBIR visuals. The Linux CI checks the Python/SQL pipeline, not the Power BI runtime.
