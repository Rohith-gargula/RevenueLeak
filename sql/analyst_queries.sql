-- 1. Month-end bridge; difference must be zero in integer pence.
SELECT month, gross_pence, credit_pence, net_invoice_pence, settlement_pence,
 adverse_pence, excess_cash_pence, pending_pence,
 net_invoice_pence-settlement_pence-adverse_pence+excess_cash_pence-pending_pence AS bridge_check
FROM v_monthly ORDER BY month;

-- 2. Rank exceptions independently of positive/negative direction; cash-at-risk first.
WITH queue AS (
 SELECT *, CASE WHEN adverse_pence>0 THEN 1 WHEN excess_cash_pence>0 THEN 2 ELSE 3 END AS priority
 FROM v_reconciliation WHERE is_exception=1
)
SELECT ROW_NUMBER() OVER(ORDER BY priority,ABS(variance_pence) DESC,invoice_id) AS triage_rank,
 invoice_id,country,kind,status,expected_pence,actual_pence,variance_pence,entry_count
FROM queue ORDER BY triage_rank;

-- 3. Report month-over-month *invoice value*, not recognized revenue.
WITH trend AS (
 SELECT month,net_invoice_pence,LAG(net_invoice_pence) OVER(ORDER BY month) AS prev
 FROM v_monthly
)
SELECT month,net_invoice_pence,prev,
 ROUND(100.0*(net_invoice_pence-prev)/NULLIF(prev,0),2) AS mom_pct
FROM trend ORDER BY month;

-- 4. Country-level review rates, excluding artificial orphan geography.
SELECT country,COUNT(*) AS invoices,SUM(is_exception) AS exceptions,
 ROUND(100.0*SUM(is_exception)/COUNT(*),2) AS exception_pct,
 SUM(adverse_pence) AS simulated_adverse_pence
FROM v_reconciliation WHERE kind<>'ORPHAN' GROUP BY country ORDER BY simulated_adverse_pence DESC;

-- 5. Duplicate payment reference evidence (ledger, not line-level sales duplicates).
SELECT invoice_id,payment_ref,COUNT(*) AS duplicate_legs,SUM(settled_pence) AS summed_pence
FROM settlement WHERE posting_date<=(SELECT close_date FROM close_policy)
GROUP BY invoice_id,payment_ref HAVING COUNT(*)>1 ORDER BY duplicate_legs DESC,invoice_id;
