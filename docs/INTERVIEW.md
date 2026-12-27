# Interview preparation

## Project explanation

RevenueLeak is a retail invoice-to-cash reconciliation case study. The pipeline reads 541,909 historical transaction lines from UCI, builds 20,945 clean invoice groups, then creates an explicitly simulated bank settlement ledger. SQL preaggregates settlement legs and preserves unmatched items, classifies gaps, and independently reconciles signed values to zero. A formula-driven Excel workbook supports case triage. The native Power BI report uses a date/country star schema, 17 DAX measures, two report pages and interactive investigative visuals. Ten calculation and grain checks matched the reconciliation outputs in Desktop.

## Interview questions

**Why not join settlements directly to invoice lines?** One-to-many fan-out would overstate invoice values. Aggregate payments by invoice key before joining.

**How did you keep missing payments and orphan events?** Combine a left join with an anti-join to retain both sides of the reconciliation.

**How distinguish timing from a problem?** Use a fixed close date and due-date policy; future events do not count as settled, not-yet-due cases do not count as exceptions.

**Why distinguish extra cash from adverse cash?** Extra receipts or unpaid refunds can create liabilities. Netting the two gaps disguises the underlying cases.

**Why integer pence?** Decimal rounding at line level and integer aggregation avoid binary floating-point reconciliation discrepancies.

**What is the real data here?** Historical invoice lines and aggregated invoice values are real; the settlement ledger and 84 cases are simulated. No actual financial leakage is established.

## CV-ready evidence

After running the project and understanding its design, adapt descriptions such as:
- Built Python/SQL retail reconciliation pipeline processing 541K historical transaction lines, normalizing 471K eligible lines into 20,945 invoice groups.
- Evaluated 84 controlled settlement exceptions, validated 20 legitimate split-payment scenarios, and reconciled the month-end bridge to £0.00 using SQL CTEs, window functions and integer-pence controls.
- Developed formula-driven Excel analytics with filterable exception queue, adjustable priority threshold, native chart and independent checks; developed a native two-page Power BI report with Power Query, star-schema relationships, 17 DAX measures and ten matched validation checks.

Avoid claiming actual recoveries, fraud detection in production, or actual operational revenue recovery. Explain the controlled simulation and be ready to demonstrate the report.
