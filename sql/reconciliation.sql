-- Preaggregate the settlement leg before joining, preventing one-to-many invoice inflation.
CREATE VIEW v_payment_by_invoice AS
SELECT invoice_id, COUNT(*) AS entry_count, COUNT(DISTINCT payment_ref) AS distinct_refs,
       SUM(settled_pence) AS actual_pence, MIN(posting_date) AS first_posting,
       MAX(posting_date) AS last_posting
FROM settlement WHERE posting_date <= (SELECT close_date FROM close_policy)
GROUP BY invoice_id;

-- Left join plus anti-join implements a full outer reconciliation (orphans are retained).
CREATE VIEW v_recon_base AS
SELECT i.invoice_id,i.invoice_date,i.country,i.kind,i.line_count,i.expected_pence,
       COALESCE(s.actual_pence,0) AS actual_pence, COALESCE(s.entry_count,0) AS entry_count,
       COALESCE(s.distinct_refs,0) AS distinct_refs,s.first_posting,s.last_posting,
       DATE(i.invoice_date,'+'||(SELECT sla_days FROM close_policy)||' days') AS due_date
FROM invoice i LEFT JOIN v_payment_by_invoice s ON i.invoice_id=s.invoice_id
UNION ALL
SELECT s.invoice_id,s.first_posting,'Unknown (orphan)','ORPHAN',0,0,
       s.actual_pence,s.entry_count,s.distinct_refs,s.first_posting,s.last_posting,NULL
FROM v_payment_by_invoice s LEFT JOIN invoice i ON s.invoice_id=i.invoice_id
WHERE i.invoice_id IS NULL;

CREATE VIEW v_reconciliation AS
WITH classified AS (
 SELECT b.*, expected_pence-actual_pence AS variance_pence,
 CASE
  WHEN kind='ORPHAN' THEN 'ORPHAN_ENTRY'
  WHEN entry_count>distinct_refs THEN 'DUPLICATE_REFERENCE'
  WHEN expected_pence=actual_pence AND last_posting>due_date THEN 'LATE_SETTLEMENT'
  WHEN expected_pence=actual_pence THEN 'MATCHED'
  WHEN due_date>(SELECT close_date FROM close_policy) AND entry_count=0 THEN 'NOT_DUE'
  WHEN kind='SALE' AND entry_count=0 THEN 'MISSING_RECEIPT'
  WHEN kind='CREDIT' AND entry_count=0 THEN 'MISSING_REFUND'
  WHEN kind='SALE' AND actual_pence<expected_pence THEN 'UNDER_RECEIPT'
  WHEN kind='SALE' AND actual_pence>expected_pence THEN 'OVER_RECEIPT'
  WHEN kind='CREDIT' AND actual_pence<expected_pence THEN 'EXCESS_REFUND'
  WHEN kind='CREDIT' AND actual_pence>expected_pence THEN 'UNDER_REFUND'
  ELSE 'UNCLASSIFIED'
 END AS status FROM v_recon_base b
)
SELECT *, CASE WHEN status IN ('MATCHED','NOT_DUE') THEN 0 ELSE 1 END AS is_exception,
 CASE WHEN status NOT IN ('MATCHED','NOT_DUE') AND variance_pence>0 THEN variance_pence ELSE 0 END AS adverse_pence,
 CASE WHEN status NOT IN ('MATCHED','NOT_DUE') AND variance_pence<0 THEN -variance_pence ELSE 0 END AS excess_cash_pence,
 CASE WHEN status='NOT_DUE' THEN variance_pence ELSE 0 END AS pending_pence
FROM classified;

CREATE VIEW v_monthly AS
SELECT SUBSTR(invoice_date,1,7) AS month,
 SUM(CASE WHEN kind='SALE' THEN expected_pence ELSE 0 END) AS gross_pence,
 -SUM(CASE WHEN kind='CREDIT' THEN expected_pence ELSE 0 END) AS credit_pence,
 SUM(expected_pence) AS net_invoice_pence,SUM(actual_pence) AS settlement_pence,
 SUM(adverse_pence) AS adverse_pence,SUM(excess_cash_pence) AS excess_cash_pence,
 SUM(pending_pence) AS pending_pence,SUM(is_exception) AS exceptions,
 SUM(CASE WHEN kind<>'ORPHAN' THEN 1 ELSE 0 END) AS invoices,
 SUM(line_count) AS lines
FROM v_reconciliation GROUP BY SUBSTR(invoice_date,1,7);
