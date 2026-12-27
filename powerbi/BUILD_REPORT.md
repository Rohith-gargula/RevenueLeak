# Build the native Power BI report

The repository includes the native `RevenueLeak.pbip` project, two pages of PBIR definitions and the TMDL semantic model, plus typed Power Query M scripts, DAX measures, dimensions, and a theme. Open it in Power BI Desktop on Windows, update the CSV source paths, and refresh. The machine-local model cache is excluded. The saved model used the direct CSV import alternative below, with `invoice_id` and `month` explicitly set to text; ten calculation and grain checks matched the Python/SQL totals. The instructions below also explain how to rebuild it from source.

## 1. Open the model data (PowerShell)

From the repository root:

```powershell
python -m revenueleak.pipeline
Resolve-Path .\data\exports
Get-Content .\data\exports\build_summary.json
```

Open Power BI Desktop and create a blank report.

## 2. Power Query

Select Home > Transform data. Create a text parameter called `pDataFolder`. Use the absolute exports directory returned above (no final slash). For each of the three files below, create a Blank Query, open Advanced Editor, paste the file contents, and rename the query exactly as shown:

| File | Query name |
|---|---|
| FactReconciliation.pq | FactReconciliation |
| DimDate.pq | DimDate |
| DimCountry.pq | DimCountry |

Open the scripts conveniently with `notepad .\powerbi\FactReconciliation.pq` and the same for each other query. Check the preview: 20,949 reconciliation rows, 334 calendar dates, a unique country column; no errors. Select Close & Apply.

Alternative: import the three CSV files via Get Data > Text/CSV, rename their tables as above, and explicitly assign dates, text and whole-number classes per the M scripts. Do not import simulated_ledger.csv into the same flat table because one-to-many events would inflate invoice totals.

## 3. Star schema

In Model view, create these active, single-direction (dimension-to-fact) relationships:

```text
DimDate[date]        1  ------  * FactReconciliation[invoice_date]
DimCountry[country]  1  ------  * FactReconciliation[country]
```

DimDate is a continuous historical calendar from January 1 to November 30. Mark it as a date table using `date` if desired. Set `month` sort by `month_number`, and do not summarize identifiers. Orphan entries are attributed to their simulated posting date and Unknown (orphan). All others are attributed to invoice date (invoice cohort, not posting calendar).

## 4. DAX

Select FactReconciliation, then Modeling > New measure. Paste each entire definition from `Measures.dax` separately. Create the listed definitions in file order. Set GBP currency formatting for money measures, whole numbers for counts and percentage for rates. Raw integer pence columns remain auditable; use the explicit GBP measures in visuals.

## 5. Report pages

Import the theme from View > Themes > Browse for themes (RevenueLeak_theme.json).

**Page 1: Executive Overview (released report)**
- Text title: RevenueLeak — Historical invoice and simulated settlement reconciliation.
- Cards: Net Invoice GBP, Simulated Posted Cash GBP, Simulated Adverse Gap GBP, Not Yet Due GBP, Simulated Exceptions, Bridge Difference GBP.
- Clustered column chart: DimDate[month]; Net Invoice GBP and Simulated Posted Cash GBP.
- Clustered column chart: DimDate[month]; Simulated Adverse Gap GBP and Simulated Excess Cash GBP.
- Country table: Invoice Count, Net Invoice GBP, Simulated Exceptions, Simulated Adverse Gap GBP and Exception Rate.
- Slicers: DimDate[month], DimCountry[country].
- Persistent subtitle: Invoice values observed; payment ledger and exceptions simulated. Jan–Nov 2011, close 30 Nov.

**Page 2: Exception Investigation (released report)**
- Page filter FactReconciliation[is_exception] = 1.
- Cards: Simulated Exceptions, Simulated Adverse Gap GBP, Simulated Excess Cash GBP, Simulated Signed Gap GBP.
- Bar chart: status by Simulated Exceptions, sorted descending.
- Invoice-level table: invoice_id, country, status, kind, invoice_date and GBP measures for expected, simulated posted, signed gap and adverse gap. Raw pence and posting metadata remain in the fact export.
- Slicers: status, country, month.
- Sort exception table by Simulated Adverse Gap GBP or use absolute signed gap as an additional measure; distinguish excess payments from adverse cash shortfalls. Late settlement cases have zero amount variance.

## 6. Validate and save

On Page 1 clear all filters and compare the cards with data/exports/build_summary.json, using pence divided by 100. In DAX query view, paste `Validate.dax` and run after measures exist. Expected results:

| Measure | Expected |
|---|---:|
| Invoice Count | 20,945 |
| Source Line Count | 471,708 |
| Gross Invoice GBP | £9,193,083.66 |
| Credit Notes GBP | £616,898.70 |
| Net Invoice GBP | £8,576,184.96 |
| Simulated Posted Cash GBP | £8,437,917.25 |
| Simulated Adverse Gap GBP | £11,032.13 |
| Simulated Excess Cash GBP | £4,134.60 |
| Not Yet Due GBP | £131,370.18 |
| Simulated Exceptions | 84 |
| Not Due Cases | 290 |
| Bridge Difference GBP | £0.00 |

Page 2 should contain 84 rows before applying slicers. The 10 late receipts have no cash variance; 20 duplicate-reference cases are controlled receipt/refund duplicates.

The released source is `powerbi/RevenueLeak.pbip` with its paired `.Report` and `.SemanticModel` folders. After successfully refreshing and validating, you may use File > Save As to produce a standalone `.pbix` file if desired. The repository does not include that binary or the local Power BI cache. The source of all invoice values is Chen (2015), UCI Online Retail, CC BY 4.0.

Microsoft references:
- https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-create-and-manage-relationships/
- https://learn.microsoft.com/power-bi/guidance/star-schema

## 7. Refresh after cloning

The published project excludes local cached data and uses neutral source paths (`C:\RevenueLeak\data\exports`). Open Transform data, update the Source step for each of the three CSV queries or rebuild them using the included `.pq` files with `pDataFolder` set to the absolute local `data/exports` directory. Preserve the text invoice identifiers and both dimension relationships. Refresh, clear the slicers and repeat all validation checks before claiming new results.
