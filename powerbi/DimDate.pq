let
    Raw = Csv.Document(File.Contents(pDataFolder & "\dim_date.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{{"date",type date},{"month",type text},{"month_number",Int64.Type},{"quarter",type text},{"year",Int64.Type}},"en-GB")
in
    Typed
