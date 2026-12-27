"""Deterministic, explicitly fictional settlement events; never actual payment records."""
from datetime import date,timedelta
from hashlib import sha256
CUTOFF=date(2011,11,30)
SLA_DAYS=2
SCENARIOS=(
 ("missing_receipt","SALE","MISSING_RECEIPT",10),
 ("under_receipt","SALE","UNDER_RECEIPT",10),
 ("over_receipt","SALE","OVER_RECEIPT",10),
 ("duplicate_receipt","SALE","DUPLICATE_REFERENCE",10),
 ("late_receipt","SALE","LATE_SETTLEMENT",10),
 ("missing_refund","CREDIT","MISSING_REFUND",10),
 ("excess_refund","CREDIT","EXCESS_REFUND",10),
 ("duplicate_refund","CREDIT","DUPLICATE_REFERENCE",10),
 ("split_control","SALE","MATCHED",20),
)
def stable(invoice):
    return sha256(("revenueleak-v1:"+invoice).encode()).hexdigest()
def simulate(invoices):
    pools={k: sorted((r for r in invoices if r["kind"]==k and abs(r["expected_pence"])>=500 and
                   date.fromisoformat(r["invoice_date"])<=CUTOFF-timedelta(days=8)),
                   key=lambda r:stable(r["invoice_id"])) for k in ("SALE","CREDIT")}
    mapping={};truth={}
    for name,kind,expected,count in SCENARIOS:
        selected,pools[kind]=pools[kind][:count],pools[kind][count:]
        if len(selected)!=count:raise ValueError("Insufficient eligible invoices for scenario "+name)
        for r in selected:
            mapping[r["invoice_id"]]=name
            truth[r["invoice_id"]]={"scenario":name,"expected_status":expected}
    ledger=[]
    def add(inv,ref,amount,posted):
        ledger.append({"entry_id":"S%07d"%(len(ledger)+1),"invoice_id":inv,"payment_ref":ref,
                       "posting_date":posted.isoformat(),"settled_pence":amount,"is_simulated":1})
    for r in invoices:
        inv=r["invoice_id"];amount=r["expected_pence"];due=date.fromisoformat(r["invoice_date"])+timedelta(days=SLA_DAYS)
        sc=mapping.get(inv,"standard");ref="PAY-"+inv
        if sc in ("missing_receipt","missing_refund"):continue
        if sc=="under_receipt":add(inv,ref,amount*3//4,due)
        elif sc=="over_receipt":add(inv,ref,amount+max(100,amount//10),due)
        elif sc=="excess_refund":add(inv,ref,amount-max(100,abs(amount)//4),due)
        elif sc in ("duplicate_receipt","duplicate_refund"):
            add(inv,ref,amount,due);add(inv,ref,amount,due)
        elif sc=="late_receipt":add(inv,ref,amount,due+timedelta(days=3))
        elif sc=="split_control":
            part=amount//2;add(inv,ref+"-A",part,due);add(inv,ref+"-B",amount-part,due)
        else:
            add(inv,ref,amount,due)
            truth[inv]={"scenario":sc,"expected_status":"NOT_DUE" if due>CUTOFF else "MATCHED"}
    # Four unmatched entries; amounts explicitly invented for the exercise.
    for i,amount in enumerate((12999,-6500,22999,-9900),1):
        inv=f"ORPHAN-{i:03d}"
        add(inv,f"PAY-{inv}",amount,CUTOFF-timedelta(days=1))
        truth[inv]={"scenario":"orphan_entry","expected_status":"ORPHAN_ENTRY"}
    return ledger,truth
