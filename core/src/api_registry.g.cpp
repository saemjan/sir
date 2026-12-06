// // DO NOT EDIT -- edit qcos.cxn and re-run: python3 tools/qcosc.py qcos.cxn
// version=3 table=4a0704ae5e5fc4da backend=qcosc
#include "api.hpp"
#include "gen.hpp"
#include "numfmt.hpp"
#include <cstdint>
#include <stdexcept>
#include <string>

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

namespace saem {
namespace {

uint64_t seed_of(const Json& a, uint64_t dflt) {
  if (!a.has("seed") || !a["seed"].isNum()) return dflt;
  return static_cast<uint64_t>(static_cast<int64_t>(a["seed"].asNum()));
}

void require_str(const Json& a, const char* k) {
  if (!a.has(k)) throw std::runtime_error(std::string("missing field: ") + k);
  if (!a[k].isStr()) throw std::runtime_error(std::string("not a string: ") + k);
}

int64_t int_req(const Json& a, const char* k) {
  if (!a.has(k) || !a[k].isNum())
    throw std::runtime_error(std::string("missing field: ") + k);
  return static_cast<int64_t>(a[k].asNum());
}

int64_t int_of(const Json& a, const char* k, int64_t dflt) {
  if (!a.has(k) || !a[k].isNum()) return dflt;
  return static_cast<int64_t>(a[k].asNum());
}

bool bool_of(const Json& a, const char* k, bool dflt) {
  if (!a.has(k) || !a[k].isNum()) return dflt;
  return a[k].asNum() != 0.0;
}

std::string str_of(const Json& a, const char* k, const char* dflt) {
  if (!a.has(k)) return dflt;
  require_str(a, k);
  return a[k].asStr();
}

Json arg_json(const Json& a, const char* k, const Json& dflt) {
  if (!a.has(k)) return dflt;
  return a[k];
}

Json req_json(const Json& a, const char* k) {
  if (!a.has(k)) throw std::runtime_error(std::string("missing field: ") + k);
  return a[k];
}

Json not_implemented(const Json&) {
  throw std::runtime_error("NOT_IMPLEMENTED");
}

Json impl_0(const Json& a) {
  (void)a;
  require_str(a, "id");
  const std::string id = a["id"].asStr();
  const int64_t seed = int_of(a, "seed", 1LL);
  return call("gen.make", a);
}

Json impl_1(const Json& a) {
  (void)a;
  require_str(a, "id");
  const std::string id = a["id"].asStr();
  const int64_t seed = int_of(a, "seed", 1LL);
  const Json params = req_json(a, "params");
  return call("gen.questionWith", a);
}

Json impl_2(const Json& a) {
  (void)a;
  require_str(a, "id");
  const std::string id = a["id"].asStr();
  const Json params = req_json(a, "params");
  return call("gen.solve", a);
}

Json impl_3(const Json& a) {
  (void)a;
  const Json x = req_json(a, "x");
  return call("gen.format", a);
}

Json impl_4(const Json& a) {
  (void)a;
  require_str(a, "key");
  const std::string key = a["key"].asStr();
  const Json value = req_json(a, "value");
  return call("qcos.latch", a);
}

Json impl_5(const Json& a) {
  (void)a;
  const Json cir = req_json(a, "cir");
  return call("qcos.exec", a);
}

Json impl_6(const Json& a) {
  (void)a;
  require_str(a, "op");
  const std::string op = a["op"].asStr();
  const Json args = arg_json(a, "args", Json::parse("{}"));
  return call("qcos.gate", a);
}

Json impl_7(const Json& a) {
  (void)a;
  const Json intent = req_json(a, "intent");
  return call("qcos.zone0", a);
}

Json impl_8(const Json& a) {
  (void)a;
  return call("qcos.boot", a);
}

Json impl_9(const Json& a) {
  (void)a;
  require_str(a, "key");
  const std::string key = a["key"].asStr();
  return call("qcos.read", a);
}

Json impl_10(const Json& a) {
  (void)a;
  return call("qcos.snapshot", a);
}

Json impl_11(const Json& a) {
  (void)a;
  return call("qcos.provenance", a);
}

Json impl_12(const Json& a) {
  (void)a;
  return call("qcos.caps", a);
}

Json impl_13(const Json& a) {
  (void)a;
  const int64_t id = int_req(a, "id");
  return call("qcos.claim", a);
}

Json impl_14(const Json& a) {
  (void)a;
  const int64_t id = int_req(a, "id");
  const int64_t status = int_req(a, "status");
  return call("qcos.complete", a);
}

Json impl_15(const Json& a) {
  (void)a;
  require_str(a, "want");
  const std::string want = a["want"].asStr();
  const std::string key = str_of(a, "key", "");
  const Json value = arg_json(a, "value", Json::parse("{}"));
  const std::string target = str_of(a, "target", "cpp");
  return call("qcos.lower", a);
}

Json impl_16(const Json& a) {
  (void)a;
  const Json cir = req_json(a, "cir");
  return call("qcos.cost", a);
}

Json impl_17(const Json& a) {
  (void)a;
  require_str(a, "topo");
  const std::string topo = a["topo"].asStr();
  const int64_t n = int_req(a, "n");
  return call("qcos.shape", a);
}

Json impl_18(const Json& a) {
  (void)a;
  return call("core.methods", a);
}

Json impl_19(const Json& a) {
  (void)a;
  return call("gen.topics", a);
}

Json impl_20(const Json& a) {
  (void)a;
  return call("gen.templates", a);
}

Json impl_21(const Json& a) {
  (void)a;
  const int64_t seed = int_of(a, "seed", 11LL);
  const int64_t y0 = int_of(a, "y0", 0LL);
  const int64_t y1 = int_of(a, "y1", 0LL);
  return call("gen.demoBank", a);
}

Json impl_22(const Json& a) {
  (void)a;
  return call("gen.vectors", a);
}

Json impl_23(const Json& a) {
  (void)a;
  require_str(a, "s");
  const std::string s = a["s"].asStr();
  return call("gen.hash32", a);
}

Json impl_24(const Json& a) {
  (void)a;
  const Json items = req_json(a, "items");
  return call("gen.makeBatch", a);
}

struct Entry { const char* name; const char* kind; Json (*fn)(const Json&); };

const Entry kRegistry[] = {
    {"gen.make", "pure", impl_0},
    {"gen.questionWith", "pure", impl_1},
    {"gen.solve", "pure", impl_2},
    {"gen.format", "pure", impl_3},
    {"qcos.latch", "resident", impl_4},
    {"qcos.exec", "resident", impl_5},
    {"qcos.gate", "gate", impl_6},
    {"qcos.zone0", "gate", impl_7},
    {"qcos.boot", "pure", impl_8},
    {"qcos.read", "resident", impl_9},
    {"qcos.snapshot", "resident", impl_10},
    {"qcos.provenance", "resident", impl_11},
    {"qcos.caps", "resident", impl_12},
    {"qcos.claim", "resident", impl_13},
    {"qcos.complete", "resident", impl_14},
    {"qcos.lower", "pure", impl_15},
    {"qcos.cost", "pure", impl_16},
    {"qcos.shape", "resident", impl_17},
    {"core.methods", "pure", impl_18},
    {"gen.topics", "pure", impl_19},
    {"gen.templates", "pure", impl_20},
    {"gen.demoBank", "pure", impl_21},
    {"gen.vectors", "pure", impl_22},
    {"gen.hash32", "pure", impl_23},
    {"gen.makeBatch", "pure", impl_24},
};

}  // namespace

const Entry* registry_begin() { return kRegistry; }
size_t registry_size() { return sizeof(kRegistry) / sizeof(kRegistry[0]); }

}  // namespace saem
