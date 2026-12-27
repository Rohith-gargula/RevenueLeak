"""Rebuild invoice reference from UCI's Online Retail workbook. Optional openpyxl."""
from collections import Counter, defaultdict
from datetime import datetime, date, timezone
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from pathlib import Path
import argparse, csv, hashlib, json, re, urllib.request, zipfile

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "data/reference"
URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
START, END = date(2011,1,1), date(2011,11,30)
def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()
def cents(quantity, price):
    return int((Decimal(str(quantity))*Decimal(str(price))*100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
def normalize(archive):
    from openpyxl import load_workbook
    group = defaultdict(lambda: {"dates":set(),"countries":set(),"lines":0,"amount_pence":0})
    counts, signed = Counter(), Counter()
    archive = Path(archive)
    with zipfile.ZipFile(archive) as z, z.open("Online Retail.xlsx") as f:
        book=load_workbook(f, read_only=True, data_only=True)
        rows=book.active.iter_rows(values_only=True)
        header=next(rows)
        assert tuple(header)==("InvoiceNo","StockCode","Description","Quantity","InvoiceDate","UnitPrice","CustomerID","Country"),header
        for invoice,stock,description,qty,dt,price,customer,country in rows:
            counts["source_rows"]+=1
            if not isinstance(dt,datetime):
                counts["invalid_date"]+=1; continue
            if not START <= dt.date() <= END:
                counts["outside_window"]+=1; continue
            try:
                q,p=Decimal(str(qty)),Decimal(str(price))
                if not q.is_finite() or not p.is_finite() or q!=q.to_integral_value():raise ValueError()
                value=cents(q,p)
            except (InvalidOperation,ValueError,TypeError):
                counts["invalid_numeric"]+=1; continue
            inv=str(invoice).upper()
            if isinstance(invoice,float) and invoice.is_integer(): inv=str(int(invoice))
            if not re.fullmatch(r"C?\d{6}",inv) or not country:
                reason="nonstandard_invoice_or_country"
            elif p<=0 or q==0 or value==0: reason="nonpositive_price_or_zero_value"
            elif (inv.startswith("C") and q>=0) or (not inv.startswith("C") and q<=0):reason="sign_mismatch"
            else:reason="eligible"
            counts[reason]+=1; signed[reason]+=value
            if reason!="eligible":continue
            rec=group[inv]
            rec["dates"].add(dt.date().isoformat());rec["countries"].add(str(country))
            rec["lines"]+=1;rec["amount_pence"]+=value
        book.close()
    out=[]
    for inv,rec in sorted(group.items()):
        if len(rec["dates"])!=1 or len(rec["countries"])!=1:
            counts["conflicting_invoice_lines"]+=rec["lines"]
            signed["conflicting_invoice_lines"]+=rec["amount_pence"]
            continue
        out.append({"invoice_id":inv,"invoice_date":next(iter(rec["dates"])),"country":next(iter(rec["countries"])),
                    "kind":"CREDIT" if inv.startswith("C") else "SALE","line_count":rec["lines"],"expected_pence":rec["amount_pence"]})
    REFERENCE.mkdir(parents=True,exist_ok=True)
    ref=REFERENCE/"invoices.csv"
    with ref.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(out[0]));writer.writeheader();writer.writerows(out)
    count=sum(x["line_count"] for x in out)
    assert count==counts["eligible"]-counts["conflicting_invoice_lines"]
    assert sum(x["expected_pence"] for x in out)==signed["eligible"]-signed["conflicting_invoice_lines"]
    manifest={"provider":"UCI Machine Learning Repository", "dataset":"Online Retail", "doi":"10.24432/C5BW33","url":URL,
      "dataset_page":"https://archive.ics.uci.edu/dataset/352/online+retail","license":"CC BY 4.0", "archive_sha256":sha(archive),
      "normalized_sha256":sha(ref),"normalized_at_utc":datetime.now(timezone.utc).isoformat(),
      "window_start":START.isoformat(),"window_end":END.isoformat(),"row_counts":dict(counts),"signed_pence_by_class":dict(signed),
      "included_invoice_count":len(out),"included_line_count":count,"included_net_pence":sum(x["expected_pence"] for x in out)}
    (REFERENCE/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print(json.dumps(manifest,indent=2))
    return manifest
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archive",type=Path);a=p.parse_args()
    archive=a.archive or ROOT/"data/raw/online_retail.zip"
    if not archive.exists():
        archive.parent.mkdir(parents=True,exist_ok=True)
        request=urllib.request.Request(URL,headers={"User-Agent":"RevenueLeak research portfolio"})
        with urllib.request.urlopen(request,timeout=120) as r, archive.open("wb") as f:
            while chunk:=r.read(1024*1024): f.write(chunk)
    normalize(archive)
