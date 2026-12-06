// // DO NOT EDIT -- edit qcos.cxn and re-run: python3 tools/qcosc.py qcos.cxn
// version=3 table=4a0704ae5e5fc4da backend=qcosc
using System;
using System.Diagnostics;
using System.IO;
using System.Text.Json.Nodes;

// HANDSHAKE core 0.5.0
// HANDSHAKE cap CAP_ATTEMPTS 3
// HANDSHAKE cap CIR_STEPS 4096
// HANDSHAKE cap EPISODIC_LIMIT 64
// HANDSHAKE cap KEEP_DETAIL 50
// HANDSHAKE cap KEY_MAX 23
// HANDSHAKE cap MAXP 19/20
// HANDSHAKE cap MAX_ACTIONS 64
// HANDSHAKE cap MAX_DELEGATION 8
// HANDSHAKE cap MAX_FACULTY 4
// HANDSHAKE cap MAX_NUDGE 3/20
// HANDSHAKE cap MAX_PROJECT_STOPS 8
// HANDSHAKE cap NAME_MAX 64
// HANDSHAKE cap WORKING_LIMIT 32
// HANDSHAKE article A0
// HANDSHAKE article A1
// HANDSHAKE article A2
// HANDSHAKE article A3
// HANDSHAKE article A4
// HANDSHAKE article A5
// HANDSHAKE article A6
// HANDSHAKE article A7
// HANDSHAKE article A8
// HANDSHAKE article A9
// HANDSHAKE method gen.make pure in:id,seed out:result
// HANDSHAKE method gen.questionWith pure in:id,seed,params out:result
// HANDSHAKE method gen.solve pure in:id,params out:result
// HANDSHAKE method gen.format pure in:x out:result
// HANDSHAKE method qcos.latch resident in:key,value out:result
// HANDSHAKE method qcos.exec resident in:cir out:result
// HANDSHAKE method qcos.gate gate in:op,args out:result
// HANDSHAKE method qcos.zone0 gate in:intent out:result
// HANDSHAKE method qcos.boot pure in: out:result
// HANDSHAKE method qcos.read resident in:key out:result
// HANDSHAKE method qcos.snapshot resident in: out:result
// HANDSHAKE method qcos.provenance resident in: out:result
// HANDSHAKE method qcos.caps resident in: out:result
// HANDSHAKE method qcos.claim resident in:id out:result
// HANDSHAKE method qcos.complete resident in:id,status out:result
// HANDSHAKE method qcos.lower pure in:want,key,value,target out:result
// HANDSHAKE method qcos.cost pure in:cir out:result
// HANDSHAKE method qcos.shape resident in:topo,n out:result
// HANDSHAKE method core.methods pure in: out:result
// HANDSHAKE method gen.topics pure in: out:result
// HANDSHAKE method gen.templates pure in: out:result
// HANDSHAKE method gen.demoBank pure in:seed,y0,y1 out:result
// HANDSHAKE method gen.vectors pure in: out:result
// HANDSHAKE method gen.hash32 pure in:s out:result
// HANDSHAKE method gen.makeBatch pure in:items out:result

namespace SaemQcos {
public static class Client {
    public static string DoorPath() {
        var env = Environment.GetEnvironmentVariable("SAEM_CLI");
        return env ?? Path.Combine("core", "build", "saem_cli");
    }

    public static JsonNode Call(string method, JsonObject args) {
        var req = new JsonObject { ["id"] = 1, ["method"] = method, ["args"] = args };
        var psi = new ProcessStartInfo {
            FileName = DoorPath(),
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
        };
        using var proc = Process.Start(psi);
        proc.StandardInput.WriteLine(req.ToJsonString());
        proc.StandardInput.Close();
        var line = proc.StandardOutput.ReadLine();
        if (!proc.WaitForExit(30000)) { proc.Kill(); throw new TimeoutException("door timed out"); }
        if (proc.ExitCode != 0 || line == null)
            throw new InvalidOperationException("door refused");
        var outObj = JsonNode.Parse(line);
        if ((int?)outObj["id"] != 1)
            throw new InvalidOperationException("id-echo mismatch");
        if ((bool?)outObj["ok"] != true)
            throw new InvalidOperationException((string)outObj["error"] ?? "door refused");
        return outObj["result"];
    }

    public static JsonNode GenMake(JsonObject args) {
        return Call("gen.make", args ?? new JsonObject());
    }

    public static JsonNode GenQuestionwith(JsonObject args) {
        return Call("gen.questionWith", args ?? new JsonObject());
    }

    public static JsonNode GenSolve(JsonObject args) {
        return Call("gen.solve", args ?? new JsonObject());
    }

    public static JsonNode GenFormat(JsonObject args) {
        return Call("gen.format", args ?? new JsonObject());
    }

    public static JsonNode QcosLatch(JsonObject args) {
        return Call("qcos.latch", args ?? new JsonObject());
    }

    public static JsonNode QcosExec(JsonObject args) {
        return Call("qcos.exec", args ?? new JsonObject());
    }

    public static JsonNode QcosGate(JsonObject args) {
        return Call("qcos.gate", args ?? new JsonObject());
    }

    public static JsonNode QcosZone0(JsonObject args) {
        return Call("qcos.zone0", args ?? new JsonObject());
    }

    public static JsonNode QcosBoot(JsonObject args) {
        return Call("qcos.boot", args ?? new JsonObject());
    }

    public static JsonNode QcosRead(JsonObject args) {
        return Call("qcos.read", args ?? new JsonObject());
    }

    public static JsonNode QcosSnapshot(JsonObject args) {
        return Call("qcos.snapshot", args ?? new JsonObject());
    }

    public static JsonNode QcosProvenance(JsonObject args) {
        return Call("qcos.provenance", args ?? new JsonObject());
    }

    public static JsonNode QcosCaps(JsonObject args) {
        return Call("qcos.caps", args ?? new JsonObject());
    }

    public static JsonNode QcosClaim(JsonObject args) {
        return Call("qcos.claim", args ?? new JsonObject());
    }

    public static JsonNode QcosComplete(JsonObject args) {
        return Call("qcos.complete", args ?? new JsonObject());
    }

    public static JsonNode QcosLower(JsonObject args) {
        return Call("qcos.lower", args ?? new JsonObject());
    }

    public static JsonNode QcosCost(JsonObject args) {
        return Call("qcos.cost", args ?? new JsonObject());
    }

    public static JsonNode QcosShape(JsonObject args) {
        return Call("qcos.shape", args ?? new JsonObject());
    }

    public static JsonNode CoreMethods(JsonObject args) {
        return Call("core.methods", args ?? new JsonObject());
    }

    public static JsonNode GenTopics(JsonObject args) {
        return Call("gen.topics", args ?? new JsonObject());
    }

    public static JsonNode GenTemplates(JsonObject args) {
        return Call("gen.templates", args ?? new JsonObject());
    }

    public static JsonNode GenDemobank(JsonObject args) {
        return Call("gen.demoBank", args ?? new JsonObject());
    }

    public static JsonNode GenVectors(JsonObject args) {
        return Call("gen.vectors", args ?? new JsonObject());
    }

    public static JsonNode GenHash32(JsonObject args) {
        return Call("gen.hash32", args ?? new JsonObject());
    }

    public static JsonNode GenMakebatch(JsonObject args) {
        return Call("gen.makeBatch", args ?? new JsonObject());
    }

}  // class Client
}  // namespace SaemQcos
