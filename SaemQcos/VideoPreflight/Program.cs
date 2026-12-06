using System.Text.Json.Nodes;
using SaemQcos;

JsonNode result = Client.QcosBoot(new JsonObject());
if ((string?)result["status"] != "OK")
{
    Console.Error.WriteLine("C++ core boot did not return status OK.");
    return 1;
}

Console.WriteLine(result.ToJsonString());
return 0;
