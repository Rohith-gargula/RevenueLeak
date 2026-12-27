let
    Raw = Csv.Document(File.Contents(pDataFolder & "\fact_reconciliation.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw,[PromoteAllScalars=true]),
    NullDates = Table.ReplaceValue(Headers,"",null,Replacer.ReplaceValue,{"first_posting","last_posting","due_date"}),
    Typed = Table.TransformColumnTypes(NullDates,{
      {"invoice_id",type text},{"invoice_date",type date},{"country",type text},{"kind",type text},
      {"line_count",Int64.Type},{"expected_pence",Int64.Type},{"actual_pence",Int64.Type},
      {"entry_count",Int64.Type},{"distinct_refs",Int64.Type},{"first_posting",type date},
      {"last_posting",type date},{"due_date",type date},{"variance_pence",Int64.Type},{"status",type text},
      {"is_exception",Int64.Type},{"adverse_pence",Int64.Type},{"excess_cash_pence",Int64.Type},
      {"pending_pence",Int64.Type},{"settlement_is_simulated",Int64.Type}},"en-GB")
in
    Typed
