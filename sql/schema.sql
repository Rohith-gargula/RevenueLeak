PRAGMA foreign_keys = ON;
CREATE TABLE invoice (
 invoice_id TEXT PRIMARY KEY, invoice_date TEXT NOT NULL, country TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('SALE','CREDIT')), line_count INTEGER NOT NULL CHECK(line_count>0),
 expected_pence INTEGER NOT NULL,
 CHECK((kind='SALE' AND expected_pence>0) OR (kind='CREDIT' AND expected_pence<0))
);
CREATE TABLE settlement (
 entry_id TEXT PRIMARY KEY, invoice_id TEXT NOT NULL, payment_ref TEXT NOT NULL,
 posting_date TEXT NOT NULL, settled_pence INTEGER NOT NULL CHECK(settled_pence<>0),
 is_simulated INTEGER NOT NULL CHECK(is_simulated=1)
);
-- No invoice foreign key: unmatched payment keys must remain visible for reconciliation.
CREATE INDEX ix_settlement_invoice ON settlement(invoice_id,posting_date);
CREATE TABLE close_policy (close_date TEXT NOT NULL, sla_days INTEGER NOT NULL);
