"""Reconcile captured actual invoice groups to an explicitly simulated ledger."""
import argparse,csv,json,sqlite3
from datetime import date,timedelta
from pathlib import Path
from .acquire import ROOT,REFERENCE,sha
from .simulation import CUTOFF,SLA_DAYS,simulate

EXPORTS=ROOT/"data/exports"
def load_reference():
    manifest=json.loads((REFERENCE/"manifest.json").read_text(encoding="utf-8"))
    path=REFERENCE/"invoices.csv"
    if sha(path)!=manifest["normalized_sha256"]:raise ValueError("Invoice reference hash mismatch")
    with path.open(encoding="utf-8",newline="") as f: rows=list(csv.DictReader(f))
    for r in rows:
        for c in ("line_count","expected_pence"):r[c]=int(r[c])
    if len(rows)!=manifest["included_invoice_count"] or sum(r["line_count"] for r in rows)!=manifest["included_line_count"] or sum(r["expected_pence"] for r in rows)!=manifest["included_net_pence"]:
        raise ValueError("Invoice reference control totals disagree")
    return rows,manifest

def query(conn,sql,args=()):
    return [dict(r) for r in conn.execute(sql,args).fetchall()]

def reconcile(invoices,ledger,db_path=":memory:"):
    conn=sqlite3.connect(db_path);conn.row_factory=sqlite3.Row
    # Fresh rebuild. Every input is included at most once.
    conn.executescript((ROOT/"sql/schema.sql").read_text(encoding="utf-8"))
    with conn:
        conn.execute("INSERT INTO close_policy VALUES (?,?)",(CUTOFF.isoformat(),SLA_DAYS))
        conn.executemany("INSERT INTO invoice VALUES (:invoice_id,:invoice_date,:country,:kind,:line_count,:expected_pence)",invoices)
        conn.executemany("INSERT INTO settlement VALUES (:entry_id,:invoice_id,:payment_ref,:posting_date,:settled_pence,:is_simulated)",ledger)
    conn.executescript((ROOT/"sql/reconciliation.sql").read_text(encoding="utf-8"))
    return conn

def export(path,rows):
    if not rows:raise ValueError("Unexpected empty export "+str(path))
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def build():
    invoices,manifest=load_reference()
    ledger,truth=simulate(invoices)
    EXPORTS.mkdir(parents=True,exist_ok=True)
    db=ROOT/"data/revenueleak.sqlite"
    tmp=db.with_suffix(".tmp")
    if tmp.exists():tmp.unlink()
    conn=reconcile(invoices,ledger,tmp)
    try:
        fact=query(conn,"SELECT * FROM v_reconciliation ORDER BY invoice_id")
        month=query(conn,"SELECT * FROM v_monthly ORDER BY month")
        status=query(conn,"SELECT status,COUNT(*) AS records,SUM(variance_pence) AS variance_pence,SUM(adverse_pence) AS adverse_pence,SUM(excess_cash_pence) AS excess_cash_pence FROM v_reconciliation GROUP BY status ORDER BY status")
        cases=query(conn,"SELECT * FROM v_reconciliation WHERE is_exception=1 ORDER BY adverse_pence DESC,ABS(variance_pence) DESC,invoice_id")
        controls=[{"invoice_id":r["invoice_id"],**truth[r["invoice_id"]],"observed_status":r["status"],
                   "matched_expected":int(r["status"]==truth[r["invoice_id"]]["expected_status"])} for r in fact]
        assert len(fact)==len(truth)==len(invoices)+4
        assert all(r["matched_expected"] for r in controls)
        assert sum(r["expected_pence"] for r in fact)==manifest["included_net_pence"]
        assert sum(r["actual_pence"] for r in fact)==sum(x["settled_pence"] for x in ledger if x["posting_date"]<=CUTOFF.isoformat())
        assert all(r["net_invoice_pence"]-r["settlement_pence"]==r["adverse_pence"]-r["excess_cash_pence"]+r["pending_pence"] for r in month)
        # Model date and country dimensions use stable, unique keys.
        d=date(2011,1,1);dates=[]
        while d<=CUTOFF:
            dates.append({"date":d.isoformat(),"month":d.strftime("%Y-%m"),"month_number":d.month,"quarter":f"Q{(d.month-1)//3+1}","year":d.year})
            d+=timedelta(days=1)
        countries=[{"country":x} for x in sorted({r["country"] for r in fact})]
        # All settlement amounts are fictional. Integer pence used end-to-end.
        for r in fact:r["settlement_is_simulated"]=1
        for r in cases:r["settlement_is_simulated"]=1
        for file,rows in [("fact_reconciliation",fact),("simulated_ledger",ledger),("dim_date",dates),("dim_country",countries),
                          ("monthly_summary",month),("status_summary",status),("exception_queue",cases),("scenario_validation",controls)]:
            export(EXPORTS/(file+".csv"),rows)
        observed_faults=sum(r["matched_expected"] for r in controls if r["scenario"] not in ("standard","split_control"))
        summary={"release":"1.0.0","close_date":CUTOFF.isoformat(),"settlement_is_simulated":True,"source_rows":manifest["row_counts"]["source_rows"],
                 "included_lines":manifest["included_line_count"],"invoices":len(invoices),"sales":sum(r["kind"]=="SALE" for r in invoices),
                 "credit_invoices":sum(r["kind"]=="CREDIT" for r in invoices),"ledger_entries":len(ledger),"reconciliation_rows":len(fact),
                 "gross_pence":sum(r["gross_pence"] for r in month),"credit_pence":sum(r["credit_pence"] for r in month),
                 "net_invoice_pence":sum(r["net_invoice_pence"] for r in month),"settlement_pence":sum(r["settlement_pence"] for r in month),
                 "adverse_pence":sum(r["adverse_pence"] for r in month),"excess_cash_pence":sum(r["excess_cash_pence"] for r in month),
                 "pending_pence":sum(r["pending_pence"] for r in month),"exceptions":len(cases),"target_faults_detected":observed_faults,
                 "target_faults":sum(r["scenario"] not in ("standard","split_control") for r in controls),"split_controls":sum(r["scenario"]=="split_control" for r in controls),
                 "all_truth_matches":sum(r["matched_expected"] for r in controls),"not_due":sum(r["status"]=="NOT_DUE" for r in fact),
                 "bridge_difference_pence":sum(r["net_invoice_pence"]-r["settlement_pence"]-r["adverse_pence"]+r["excess_cash_pence"]-r["pending_pence"] for r in month)}
        (EXPORTS/"build_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    finally:conn.close()
    tmp.replace(db)
    print(json.dumps(summary,indent=2))
    return summary

if __name__=="__main__":
    build()
