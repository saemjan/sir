#include "api.hpp"
#include "qcos.hpp"

#include <cstdint>
#include <cmath>
#include <limits>
#include <stdexcept>
#include <string>

namespace saem {
namespace qcos {

Working g_working;
Provenance g_prov;
Episodic g_episodic;

namespace {

void require(const Json& args, const char* field, Json::Type type) {
  if (!args.has(field))
    throw std::runtime_error(std::string("missing required field: ") + field);
  if (args[field].type() != type)
    throw std::runtime_error(std::string("invalid field type: ") + field);
}

const Json& cir_steps(const Json& cir) {
  if (cir.isArr()) return cir;
  if (cir.isObj() && cir.has("steps") && cir["steps"].isArr())
    return cir["steps"];
  throw std::runtime_error("cir must be an array or an object with steps");
}

uint32_t uint32_arg(const Json& args, const char* field) {
  require(args, field, Json::Num);
  const double value = args[field].asNum();
  if (!std::isfinite(value) || value < 0 ||
      value > static_cast<double>(std::numeric_limits<uint32_t>::max()) ||
      std::floor(value) != value)
    throw std::runtime_error(std::string("field must be a uint32: ") + field);
  return static_cast<uint32_t>(value);
}

int32_t int32_arg(const Json& args, const char* field) {
  require(args, field, Json::Num);
  const double value = args[field].asNum();
  if (!std::isfinite(value) ||
      value < static_cast<double>(std::numeric_limits<int32_t>::min()) ||
      value > static_cast<double>(std::numeric_limits<int32_t>::max()) ||
      std::floor(value) != value)
    throw std::runtime_error(std::string("field must be an int32: ") + field);
  return static_cast<int32_t>(value);
}

Json gate_result(const Verdict& verdict) {
  Json result = Json::object();
  result.set("pass", verdict.ok);
  result.set("code", verdict.code);
  if (!verdict.ok) result.set("error", verdict.error);
  return result;
}

const Registrar qcos_boot("qcos.boot", [](const Json&) {
  Json result = constitution_json();
  result.set("status", "OK");
  return result;
});

const Registrar qcos_latch("qcos.latch", [](const Json& args) {
  require(args, "key", Json::Str);
  if (!args.has("value")) throw std::runtime_error("missing required field: value");
  const std::string key = args["key"].asStr();
  const Verdict verdict = gate("latch", args);
  if (!verdict.ok) throw std::runtime_error(verdict.error);
  if (!g_working.latch(key, args["value"]))
    throw std::runtime_error("working store refused value");
  g_prov.append("latch", key, "qcos.latch");
  g_episodic.push(Json::object().set("op", "latch").set("key", key));
  Json result = Json::object();
  result.set("ok", true);
  result.set("id", static_cast<double>(g_arena.next_id));
  return result;
});

const Registrar qcos_read("qcos.read", [](const Json& args) {
  require(args, "key", Json::Str);
  const std::string key = args["key"].asStr();
  const Verdict verdict = gate("read", args);
  if (!verdict.ok) throw std::runtime_error(verdict.error);
  Json result = Json::object();
  result.set("found", g_working.has(key));
  if (g_working.has(key)) result.set("value", g_working.read(key));
  return result;
});

const Registrar qcos_gate("qcos.gate", [](const Json& args) {
  require(args, "op", Json::Str);
  const Json empty = Json::object();
  return gate_result(gate(args["op"].asStr(),
                          args.has("args") ? args["args"] : empty));
});

const Registrar qcos_zone0("qcos.zone0", [](const Json& args) {
  if (!args.has("intent")) throw std::runtime_error("missing required field: intent");
  return gate_result(gate("lower", args["intent"]));
});

const Registrar qcos_snapshot("qcos.snapshot", [](const Json&) {
  Json result = Json::object();
  result.set("working", g_working.snapshot());
  result.set("souls", g_working.souls());
  result.set("episodic", g_episodic.recent(EPISODIC_LIMIT));
  return result;
});

const Registrar qcos_provenance("qcos.provenance", [](const Json&) {
  Json result = Json::object();
  result.set("tick", static_cast<double>(g_prov.tick));
  result.set("prev", g_prov.prev);
  result.set("verified", g_prov.verify() == "OK");
  result.set("log", g_prov.log);
  return result;
});

const Registrar qcos_caps("qcos.caps", [](const Json&) {
  Json result = caps_report();
  result.set("key_max", KEY_MAX);
  result.set("name_max", NAME_MAX);
  result.set("cir_steps", CIR_STEPS);
  result.set("episodic_count",
             static_cast<double>(g_episodic.count < EPISODIC_LIMIT
                                     ? g_episodic.count
                                     : EPISODIC_LIMIT));
  return result;
});

struct ClaimSlot {
  uint32_t id = 0;
  bool active = false;
};
ClaimSlot claims[WORKING_LIMIT];

const Registrar qcos_claim("qcos.claim", [](const Json& args) {
  const uint32_t id = uint32_arg(args, "id");
  if (id == 0) throw std::runtime_error("id must be a positive integer");
  for (const ClaimSlot& claim : claims)
    if (claim.active && claim.id == id)
      throw std::runtime_error("id is already claimed");
  for (ClaimSlot& claim : claims) {
    if (claim.active) continue;
    claim.id = id;
    claim.active = true;
    g_prov.append("claim", std::to_string(id), "qcos.claim");
    return Json::object().set("id", static_cast<double>(id)).set("claimed", true);
  }
  ++g_arena.debt_refusals;
  throw std::runtime_error("claim table exhausted");
});

const Registrar qcos_complete("qcos.complete", [](const Json& args) {
  const uint32_t id = uint32_arg(args, "id");
  const int32_t status = int32_arg(args, "status");
  for (ClaimSlot& claim : claims) {
    if (!claim.active || claim.id != id) continue;
    claim = ClaimSlot{};
    g_prov.append("complete", std::to_string(id), "qcos.complete");
    return Json::object().set("ok", true).set("status", status);
  }
  throw std::runtime_error("id has no active claim");
});

const Registrar qcos_lower("qcos.lower", [](const Json& args) {
  require(args, "want", Json::Str);
  const std::string action = args["want"].asStr();
  Json step = Json::object();
  if (action == "store") {
    require(args, "key", Json::Str);
    if (!args.has("value")) throw std::runtime_error("missing required field: value");
    step.set("op", "set");
    step.set("key", args["key"]);
    step.set("value", args["value"]);
  } else if (action == "release") {
    require(args, "key", Json::Str);
    step.set("op", "release");
    step.set("key", args["key"]);
  } else {
    throw std::runtime_error("unsupported lower operation: " + action);
  }
  Json steps = Json::array();
  steps.push(step);
  Json result = Json::object();
  result.set("type", "CIR");
  result.set("steps", steps);
  g_prov.append("lower", action, "qcos.lower");
  return result;
});

const Registrar qcos_exec("qcos.exec", [](const Json& args) {
  if (!args.has("cir")) throw std::runtime_error("missing required field: cir");
  const Json& steps = cir_steps(args["cir"]);
  if (steps.size() > static_cast<size_t>(CIR_STEPS))
    throw std::runtime_error("cir exceeds step limit");

  Working candidate = g_working;
  const Arena arena_before = g_arena;
  Json trace = Json::array();
  std::string last_key;
  try {
    for (const Json& step : steps.arr()) {
      if (!step.isObj() || !step.has("op") || !step["op"].isStr())
        throw std::runtime_error("each cir step must have a string op");
      const std::string op = step["op"].asStr();
      Json row = Json::object();
      row.set("op", op);
      if (op == "set" || op == "latch") {
        require(step, "key", Json::Str);
        if (!step.has("value")) throw std::runtime_error("set step missing value");
        last_key = step["key"].asStr();
        if (!candidate.latch(last_key, step["value"]))
          throw std::runtime_error("working store refused set step");
        row.set("key", last_key);
      } else if (op == "get") {
        require(step, "key", Json::Str);
        last_key = step["key"].asStr();
        if (!candidate.has(last_key)) throw std::runtime_error("get step key not found");
        row.set("value", candidate.read(last_key));
      } else if (op == "release") {
        require(step, "key", Json::Str);
        last_key = step["key"].asStr();
        if (!candidate.has(last_key)) throw std::runtime_error("release step key not found");
        candidate.release(last_key);
      } else if (op == "add") {
        require(step, "a", Json::Str);
        require(step, "b", Json::Str);
        require(step, "dst", Json::Str);
        const Json lhs = candidate.read(step["a"].asStr());
        const Json rhs = candidate.read(step["b"].asStr());
        if (!lhs.isNum() || !rhs.isNum())
          throw std::runtime_error("add operands must reference numeric values");
        const double value = lhs.asNum() + rhs.asNum();
        if (!finite_num(Json(value)))
          throw std::runtime_error("add produced a non-finite value");
        last_key = step["dst"].asStr();
        if (!candidate.latch(last_key, Json(value)))
          throw std::runtime_error("working store refused add result");
        row.set("key", last_key);
        row.set("value", value);
      } else {
        throw std::runtime_error("unsupported cir operation: " + op);
      }
      trace.push(row);
    }
  } catch (...) {
    g_arena = arena_before;
    ++g_arena.debt_refusals;
    throw;
  }

  g_working = candidate;
  for (const Json& row : trace.arr()) {
    const std::string op = row["op"].asStr();
    g_prov.append(op, row.has("key") ? row["key"].asStr() : "", "qcos.exec");
    g_episodic.push(row);
  }
  Json result = Json::object();
  result.set("ok", true);
  result.set("steps", trace);
  if (!last_key.empty() && g_working.has(last_key)) {
    result.set("dst", last_key);
    result.set("value", g_working.read(last_key));
  }
  return result;
});

const Registrar qcos_cost("qcos.cost", [](const Json& args) {
  if (!args.has("cir")) throw std::runtime_error("missing required field: cir");
  const size_t count = cir_steps(args["cir"]).size();
  Json result = Json::object();
  result.set("work", static_cast<double>(count));
  result.set("span", static_cast<double>(count));
  result.set("steps", static_cast<double>(count));
  return result;
});

const Registrar qcos_shape("qcos.shape", [](const Json& args) {
  require(args, "topo", Json::Str);
  const uint32_t n = uint32_arg(args, "n");
  const std::string topology = args["topo"].asStr();
  if (topology != "LINE" && topology != "GRID" && topology != "GRAPH")
    throw std::runtime_error("unsupported topology");
  if (n == 0 || n > CIR_STEPS)
    throw std::runtime_error("n is outside the supported bound");
  Json result = Json::object();
  result.set("topology", topology);
  result.set("n", static_cast<double>(n));
  return result;
});

const Registrar core_methods("core.methods", [](const Json&) {
  Json result = Json::array();
  for (const std::string& method : methods()) result.push(method);
  return result;
});

}  // namespace
}  // namespace qcos
}  // namespace saem
