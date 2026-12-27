import csv,json,sqlite3,unittest
from datetime import date
from pathlib import Path
from revenueleak.acquire import cents,ROOT,REFERENCE,sha
from revenueleak.pipeline import load_reference,reconcile,query,EXPORTS
from revenueleak.simulation import simulate,CUTOFF

class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.invoices,cls.manifest=load_reference()
        cls.ledger,cls.truth=simulate(cls.invoices)
        cls.conn=reconcile(cls.invoices,cls.ledger)
        cls.fact=query(cls.conn,"SELECT * FROM v_reconciliation")
        cls.by_id={r["invoice_id"]:r for r in cls.fact}
        cls.month=query(cls.conn,"SELECT * FROM v_monthly")
        cls.summary=json.loads((EXPORTS/"build_summary.json").read_text())
    @classmethod
    def tearDownClass(cls):cls.conn.close()
    def test_rounding_positive(self):self.assertEqual(cents(3,"0.125"),38)
    def test_rounding_negative(self):self.assertEqual(cents(-3,"0.125"),-38)
    def test_original_row_control(self):self.assertEqual(self.manifest["row_counts"]["source_rows"],541909)
    def test_source_disposition(self):
        c=self.manifest["row_counts"]
        self.assertEqual(c["source_rows"],sum(v for k,v in c.items() if k not in ("source_rows","conflicting_invoice_lines")))
        self.assertEqual(c["eligible"]-c.get("conflicting_invoice_lines",0),471708)
    def test_reference_hash(self):self.assertEqual(sha(REFERENCE/"invoices.csv"),self.manifest["normalized_sha256"])
    def test_expected_invoice_grain(self):
        self.assertEqual(len(self.invoices),20945)
        self.assertEqual(len({r["invoice_id"] for r in self.invoices}),len(self.invoices))
    def test_signs(self):
        self.assertTrue(all((r["kind"]=="SALE")== (r["expected_pence"]>0) for r in self.invoices))
    def test_scope(self):self.assertTrue(all("2011-01-01"<=r["invoice_date"]<="2011-11-30" for r in self.invoices))
    def test_actual_totals(self):
        self.assertEqual(sum(r["expected_pence"] for r in self.invoices),857618496)
        self.assertEqual(sum(r["line_count"] for r in self.invoices),471708)
    def test_simulation_deterministic(self):self.assertEqual(simulate(self.invoices),(self.ledger,self.truth))
    def test_simulated_flag(self):self.assertTrue(all(r["is_simulated"]==1 for r in self.ledger))
    def test_recon_no_double_count(self):
        self.assertEqual(len(self.fact),20949)
        self.assertEqual(sum(r["expected_pence"] for r in self.fact),857618496)
    def test_expected_status_all(self):
        self.assertEqual(set(self.by_id),set(self.truth))
        for key,val in self.truth.items():self.assertEqual(self.by_id[key]["status"],val["expected_status"],key)
    def test_target_count(self):self.assertEqual(sum(r["is_exception"] for r in self.fact),84)
    def test_orphans_retained(self):self.assertEqual(sum(r["status"]=="ORPHAN_ENTRY" for r in self.fact),4)
    def test_split_control(self):
        keys=[k for k,t in self.truth.items() if t["scenario"]=="split_control"]
        self.assertEqual(len(keys),20)
        self.assertTrue(all(self.by_id[k]["entry_count"]==2 and self.by_id[k]["status"]=="MATCHED" for k in keys))
    def test_duplicate_reference(self):
        rows=[r for r in self.fact if r["status"]=="DUPLICATE_REFERENCE"]
        self.assertEqual(len(rows),20)
        self.assertTrue(all(r["entry_count"]>r["distinct_refs"] for r in rows))
    def test_late_no_variance(self):
        rows=[r for r in self.fact if r["status"]=="LATE_SETTLEMENT"]
        self.assertEqual(len(rows),10)
        self.assertTrue(all(r["variance_pence"]==0 and r["last_posting"]>r["due_date"] for r in rows))
    def test_cutoff(self):
        actual=sum(r["settled_pence"] for r in self.ledger if r["posting_date"]<=CUTOFF.isoformat())
        self.assertEqual(sum(r["actual_pence"] for r in self.fact),actual)
        self.assertEqual(sum(r["status"]=="NOT_DUE" for r in self.fact),290)
    def test_pending_not_exception(self):
        self.assertTrue(all(r["adverse_pence"]==0 and r["excess_cash_pence"]==0 and not r["is_exception"] for r in self.fact if r["status"]=="NOT_DUE"))
    def test_monthly_bridge(self):
        self.assertEqual(len(self.month),11)
        for r in self.month:self.assertEqual(r["net_invoice_pence"]-r["settlement_pence"],r["adverse_pence"]-r["excess_cash_pence"]+r["pending_pence"])
    def test_no_netting_cash_gaps(self):
        self.assertEqual(sum(r["adverse_pence"] for r in self.fact),1103213)
        self.assertEqual(sum(r["excess_cash_pence"] for r in self.fact),413460)
    def test_sql_queries(self):
        sql=(ROOT/"sql/analyst_queries.sql").read_text()
        # Each statement is a SELECT/CTE; executable evidence, not illustrative pseudo-code.
        sql="\n".join(line for line in sql.splitlines() if not line.lstrip().startswith("--"))
        queries=[q.strip() for q in sql.split(";") if q.strip()]
        for q in queries:self.assertTrue(self.conn.execute(q).fetchall())
    def test_export_matches_replay(self):
        for key in ["net_invoice_pence","settlement_pence","adverse_pence","excess_cash_pence","pending_pence"]:
            self.assertEqual(self.summary[key],sum(r[key] for r in self.month))
        self.assertEqual(self.summary["bridge_difference_pence"],0)
    def test_dimensions_cover_fact(self):
        for file,key,fact_key in [("dim_date.csv","date","invoice_date"),("dim_country.csv","country","country")]:
            with (EXPORTS/file).open(encoding="utf-8",newline="") as f: vals=[r[key] for r in csv.DictReader(f)]
            self.assertEqual(len(vals),len(set(vals)))
            self.assertTrue({r[fact_key] for r in self.fact}<=set(vals))

class SmallCases(unittest.TestCase):
    def test_missing_refund_direction(self):
        inv=[{"invoice_id":"C123456","invoice_date":"2011-01-01","country":"UK","kind":"CREDIT","line_count":1,"expected_pence":-1000}]
        c=reconcile(inv,[])
        try:
            r=query(c,"SELECT * FROM v_reconciliation")[0]
            self.assertEqual((r["status"],r["variance_pence"],r["adverse_pence"],r["excess_cash_pence"]),("MISSING_REFUND",-1000,0,1000))
        finally:c.close()
    def test_duplicate_key_rejected(self):
        inv={"invoice_id":"123456","invoice_date":"2011-01-01","country":"UK","kind":"SALE","line_count":1,"expected_pence":1000}
        with self.assertRaises(sqlite3.IntegrityError):reconcile([inv,inv],[])
    def test_ledger_rejects_non_simulated(self):
        row={"entry_id":"S1","invoice_id":"1","payment_ref":"R1","posting_date":"2011-01-01","settled_pence":100,"is_simulated":0}
        with self.assertRaises(sqlite3.IntegrityError):reconcile([], [row])

if __name__=="__main__":unittest.main()
