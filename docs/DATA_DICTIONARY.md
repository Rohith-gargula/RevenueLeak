# Data dictionary

## Reference and settlement

| Field | Meaning |
|---|---|
| invoice_id | Source invoice or credit-note ID; orphan keys are fictional |
| invoice_date | Historical source invoice date (or simulated posting date for orphans in the fact) |
| country | Source country; orphans labeled Unknown (orphan) |
| kind | SALE, CREDIT or ORPHAN |
| line_count | Number of retained original transaction lines; zero for orphan |
| expected_pence | Signed historical invoice total, zero for orphan |
| entry_id | Unique synthetic event ID |
| payment_ref | Simulated settlement reference; repeats intentionally injected |
| posting_date | Simulated posting date |
| settled_pence | Signed simulated payment |
| is_simulated | Mandatory 1 for ledger entries |

## Fact reconciliation

One row per invoice or orphan key. entry_count and distinct_refs count simulated settlement legs up to close; first_posting and last_posting can be null when no event posted. due_date is invoice date plus assumed two calendar days, null for orphan. actual_pence is the **simulated** net posted amount, never an actual bank record. variance_pence = expected_pence - actual_pence. status is the rule-based case class. is_exception excludes MATCHED and NOT_DUE. adverse_pence and excess_cash_pence are nonnegative directional cash gaps for exception cases. pending_pence can be positive or negative. settlement_is_simulated is always 1.

## Outputs

| File | Grain |
|---|---|
| fact_reconciliation.csv | invoice or orphan, as of cutoff |
| simulated_ledger.csv | fictional settlement event (including after-close events) |
| dim_date.csv | calendar day |
| dim_country.csv | country |
| monthly_summary.csv | cohort month |
| exception_queue.csv | flagged invoice/orphan |
| scenario_validation.csv | one targeted or control label per fact key |
| status_summary.csv | case class |
| build_summary.json | release totals |

All exported monetary fields ending in _pence are integer GBP pence. Divide by 100 for reporting. Gross and credit totals are positive magnitudes; net invoice value is gross minus credit. No actual cash payment data is present.
