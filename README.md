# RevenueLeak | Invoice-to-Cash Reconciliation & Revenue Assurance

![RevenueLeak project cover](https://raw.githubusercontent.com/Rohith-gargula/Rohith-gargula/main/gallery/RevenueLeak-cover.svg)

[![Python/SQL checks](https://github.com/Rohith-gargula/RevenueLeak/actions/workflows/ci.yml/badge.svg)](https://github.com/Rohith-gargula/RevenueLeak/actions/workflows/ci.yml) · [MIT software license](LICENSE) · [Data attribution](DATA_LICENSE.md)

**A finance analytics case study that separates payment exceptions from ordinary settlement timing differences.** RevenueLeak transforms historical retail invoices into an auditable reconciliation dataset, then uses a controlled, simulated settlement ledger to demonstrate how finance teams can investigate discrepancies without double-counting transactions or treating all outstanding cash as lost revenue.

**Tools:** Python · SQL (SQLite; CTEs, window functions, joins) · ETL · Power BI (Power Query, star schema, DAX, native PBIP project) · Excel · GitHub Actions · automated testing

## Recruiter quick view

| Business/technical result | Verified value |
|---|---:|
| Original transaction lines processed | 541,909 |
| Eligible invoice lines / actual invoice groups | 471,708 / 20,945 |
| Net historical invoice value | £8,576,184.96 |
| Controlled simulated exceptions detected | 84 of 84 |
| Legitimate split payments correctly matched | 20 of 20 |
| Month-end reconciliation residual | £0.00 |
| Automated Python tests | 28 tests |
| Native Power BI validation | 10 calculation and grain checks matched Python/SQL outputs |

**Data distinction:** invoices come from the UCI Online Retail dataset. Settlement events, payment/refund exceptions, timing rules and cash gaps are simulated; no real losses, bank receipts, fraud or recoveries are claimed. Invoice amounts are not audited recognized revenue.

## Power BI report previews

The following screenshots were captured from the running native Power BI Desktop report. The underlying invoice data is historical; settlement records and exceptions are controlled simulations. The report can be inspected visually here without installing Power BI.

### Executive overview

Monitor invoice value, simulated posted cash, adverse gaps, pending amounts and the reconciliation control. Month and country filters support a closer look at trends and geographic exposure.

<details>
<summary>View Power BI Desktop executive overview</summary>

![Power BI Desktop executive overview showing net invoices, simulated cash, 84 simulated exceptions and a zero bridge residual](docs/powerbi-executive-overview.webp)

</details>

### Exception investigation

Review simulated exception categories, compare adverse and excess cash separately, and inspect invoice-level cases ranked by simulated adverse gap. Pending cases are excluded from exceptions.

<details>
<summary>View Power BI Desktop exception investigation</summary>

![Power BI Desktop exception investigation showing the exception breakdown and invoice-level review queue](docs/powerbi-exception-investigation.webp)

</details>

## Business finding: timing is not leakage

At the 30 November 2011 close, the historical net invoice value and simulated cash differ by **£138,267.71**. The rule-based reconciliation explains the entire difference:

| Close bridge | Amount (GBP) |
|---|---:|
| Observed gross invoice value | £9,193,083.66 |
| Less credit notes | £616,898.70 |
| Observed net invoice value | £8,576,184.96 |
| Less simulated posted cash | £8,437,917.25 |
| **Signed difference** | **£138,267.71** |
| Simulated adverse gap | £11,032.13 |
| Less simulated excess cash gap | £4,134.60 |
| Plus simulated signed not-yet-due gap (290 groups) | £131,370.18 |
| **Unexplained bridge residual** | **£0.00** |

This supports a practical finance workflow: defer not-yet-due items, investigate unmatched receipts/refunds, review duplicate references, and separate late but fully settled cases from monetary discrepancies. The deterministic **84/84** outcome verifies injected scenarios rather than measuring real-world predictive accuracy.

## Explore the analytical deliverables

| Deliverable | What it demonstrates |
|---|---|
| [Native Power BI project (.pbip)](powerbi/RevenueLeak.pbip) | Executive overview and invoice-level exception investigation; country/month/status filters, KPI measures and financial trends |
| [Report definitions](powerbi/RevenueLeak.Report/definition/) · [Semantic model](powerbi/RevenueLeak.SemanticModel/definition/) | Source-control-friendly PBIR visuals and TMDL model definitions; inspect the native report, table relationships, and authored DAX |
| [Power BI methodology](powerbi/BUILD_REPORT.md) | Power Query, three-table star schema, 17 DAX measures, replay and validation instructions |
| [Native Excel workbook (.xlsx)](excel/RevenueLeak_Analytics.xlsx) | Formula-driven audit controls, monthly reconciliation, native chart and filterable exception queue with adjustable priority threshold |
| [SQL analyst queries](sql/analyst_queries.sql) | CTEs, left/anti-joins, conditional aggregation, ranking and month-on-month LAG |
| [Machine-readable results](data/exports/build_summary.json) | Reproducible counts, financial control totals and complete simulation outcomes |

Clone the repository and open `powerbi/RevenueLeak.pbip` in Power BI Desktop (Windows). The two pages are **Executive Overview** and **Exception Investigation**. This is a native Power BI Project in PBIR/TMDL source format, not a standalone PBIX file or HTML dashboard. The local Power BI cache is deliberately excluded. Rebind the three CSV sources to your clone and refresh before viewing data. GitHub supports source review but does not host an interactive Power BI service report. For immediate exploration without Power BI, open the Excel workbook.

<details>
<summary>View Excel workbook preview — release snapshot</summary>

![Excel workbook preview — release snapshot](docs/excel-preview.png)

</details>

## How the pipeline works

```mermaid
flowchart LR
    A[Observed UCI invoice lines] --> B[Python ETL: normalize and aggregate]
    B --> C[Historical invoice groups]
    C --> D[Deterministic simulated settlements]
    C --> E[SQL reconciliation]
    D --> E
    E --> F[Case classification and close bridge]
    F --> G[Excel audit workbook]
    F --> H[Power BI star schema and DAX]
```

- **Extract and transform:** use a reproducible, attributed source snapshot; filter to January–November 2011, validate invoice identifiers and credit-note signs, and aggregate eligible lines into invoice groups.
- **Load and reconcile:** load the historical reference and fictional ledger into SQLite; aggregate settlement legs before joining, retain missing and orphan keys via left/anti-joins, and calculate signed gaps in integer pence.
- **Analyze and communicate:** classify cases by status, compare monthly invoice cohorts, rank discrepancies, and create clear, filterable Excel and Power BI outputs.
- **Validate:** automated tests cover reference hashes, expected grain, sign conventions, cutoff, duplicate references, missing refunds, valid splits and monthly/global bridge totals. The Power BI fact contains 20,949 distinct keys (20,945 invoice groups plus four simulated orphans).

### Semantic model

```text
DimDate[date]       (1) ─── (*) FactReconciliation[invoice_date]
DimCountry[country] (1) ─── (*) FactReconciliation[country]
```

Single-direction relationships filter the invoice-level fact. `invoice_id` is text to preserve credit-note and orphan identifiers; explicit DAX measures convert integer pence to GBP. The date grain is invoice cohort, not bank posting calendar. See [measure definitions](powerbi/Measures.dax) and [validation query](powerbi/Validate.dax).

## Reproduce the results locally

Python 3.10+; core ETL/replay uses the standard library. The repository includes normalized reference data, so no download or API key is required for the default replay.

```powershell
python -m revenueleak.pipeline
python -m unittest discover -s tests -v
Start-Process .\excel\RevenueLeak_Analytics.xlsx
Start-Process .\powerbi\RevenueLeak.pbip
```

The pipeline rebuilds a local SQLite database and CSV exports. The Excel file is a formula-driven release snapshot; it must be refreshed and revalidated for new data. The native Power BI project is published without its machine-local data cache. In Power Query, point the fact, date and country sources to the CSV files in your clone’s `data/exports` directory, then Close & Apply and refresh. Published source paths use the neutral example directory `C:\RevenueLeak\data\exports`; update them to your actual location or use the supplied M queries and `pDataFolder` parameter. See the [Power BI guide](powerbi/BUILD_REPORT.md).

Optional original-source reacquisition:

```powershell
python -m pip install -r requirements-acquisition.txt
python -m revenueleak.acquire
python -m revenueleak.pipeline
```

The original approximately 23 MB source workbook is not redistributed. The [reference manifest](data/reference/manifest.json) records source provenance and hashes. GitHub Actions runs the Python/SQL replay and automated tests; it does not run the Windows Power BI Desktop engine.

## Documentation and limitations

- [Business findings and recommended review actions](docs/FINDINGS.md)
- [Technical design and reconciliation methodology](docs/TECHNICAL.md)
- [Data dictionary and table grain](docs/DATA_DICTIONARY.md)
- [Interview discussion and project evidence](docs/INTERVIEW.md)
- [Data license and attribution](DATA_LICENSE.md)

The two-calendar-day settlement assumption and cutoff are fictional controls. A production design would require independently sourced processor/bank records, fees, payment calendars, partial settlement rules, refunds and chargeback policy. This is a reproducible portfolio case study, not a deployed financial recovery system.

**Author:** Rohith Goud Gargula · [GitHub](https://github.com/Rohith-gargula)

Software and documentation: MIT, subject to the author's rights. Source data: Chen, D. (2015), [Online Retail](https://doi.org/10.24432/C5BW33), UCI Machine Learning Repository, CC BY 4.0; see [DATA_LICENSE.md](DATA_LICENSE.md).
