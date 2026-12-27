let
    Raw = Csv.Document(File.Contents(pDataFolder & "\dim_country.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{{"country",type text}})
in
    Typed
