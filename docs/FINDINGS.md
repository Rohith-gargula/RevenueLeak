# Verified release evidence

The actual invoice values are separate from all synthetic settlement results.

## Source processing

541,909 source lines read. 68,006 were outside January–November 2011; 2,192 had nonpositive price or zero value; three had nonstandard invoice identifiers or country (signed line amount -£11,062.06). 471,708 eligible lines remain, aggregated into 20,945 invoice groups: 17,581 sale and 3,364 credit groups. No conflicting date/country group was found. The dataset does not identify a unique transaction-line ID, so repeated-looking rows were not blindly removed.

Observed gross invoiced value £9,193,083.66 minus credit notes £616,898.70 yields £8,576,184.96 net invoice value. November is the highest net invoice-value cohort in the included months (£1,461,756.25). Credit value is 6.7% of gross invoice value across the full included window. These are transaction-derived figures, not audited recognized revenue.

## Fictional close exercise

| Metric | Value |
|---|---:|
| Invoice/credit-note groups | 20,945 |
| Orphan settlement keys | 4 |
| Simulated posted cash | £8,437,917.25 |
| Signed close difference | £138,267.71 |
| Adverse gap | £11,032.13 |
| Excess cash gap | £4,134.60 |
| Signed not-yet-due gap | £131,370.18 |
| Bridge residual | £0.00 |

The large close difference is largely timing: 290 groups are not due by the end-of-November cutoff. The exercise deliberately separates these from exceptions.

| Exception class | Cases |
|---|---:|
| Duplicate reference (sales/credits) | 20 |
| Missing receipt | 10 |
| Under receipt | 10 |
| Over receipt | 10 |
| Missing refund | 10 |
| Excess refund | 10 |
| Late settlement | 10 |
| Orphan entry | 4 |
| Total | 84 |

All targeted injected exceptions were detected, while 20 split-payment controls were matched. The entire 20,949-row reconciliation agreed with the scenario validation labels; this is a controlled deterministic simulation and not a statistical accuracy estimate. Standard matched cases count 20,575, including the split controls.

## Suggested operational responses

- Missing or underpaid sale: verify payer reference, source documents and due date before follow-up.
- Duplicate references and excess refund: compare underlying settlement IDs and refund authorization.
- Missing refund and over-receipt: verify outstanding customer obligation; surplus cash is not necessarily beneficial.
- Orphan: trace reference/date, assign to invoice where independently confirmed, otherwise flag unresolved.
- Late but fully matched: review timing/SLA, not cash loss.
- Not yet due: defer to a subsequent close.

## Verification

28 Python tests passed, including monetary controls, deterministic simulations, actual-source manifest, invoice grain, edge cases, duplicate reference handling, as-of cutoff and SQL queries. The Excel workbook has five sheets, one native chart, an Excel table with filters, formula-based controls and a live threshold. The saved workbook was checked for formulas/formatting and recalculated in LibreOffice; all nine independent audit differences equal zero. At a £500 priority threshold six cases are flagged; lowering the threshold to £1 raises this to 74 cases, and restoring £500 restores six. Native Microsoft Excel and Power BI Desktop are not available in the authoring environment and require user-side verification.

Machine-readable results are in data/exports/build_summary.json, monthly_summary.csv, exception_queue.csv and scenario_validation.csv.
