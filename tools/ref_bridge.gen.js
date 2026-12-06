// // DO NOT EDIT -- edit qcos.cxn and re-run: python3 tools/qcosc.py qcos.cxn
// version=3 table=4a0704ae5e5fc4da backend=qcosc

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

const METHODS = {
  "gen.make": {
    "kind": "pure",
    "ins": [
      "id",
      "seed"
    ],
    "outs": [
      "result"
    ]
  },
  "gen.questionWith": {
    "kind": "pure",
    "ins": [
      "id",
      "seed",
      "params"
    ],
    "outs": [
      "result"
    ]
  },
  "gen.solve": {
    "kind": "pure",
    "ins": [
      "id",
      "params"
    ],
    "outs": [
      "result"
    ]
  },
  "gen.format": {
    "kind": "pure",
    "ins": [
      "x"
    ],
    "outs": [
      "result"
    ]
  },
  "qcos.latch": {
    "kind": "resident",
    "ins": [
      "key",
      "value"
    ],
    "outs": [
      "result"
    ]
  },
  "qcos.exec": {
    "kind": "resident",
    "ins": [
      "cir"
    ],
    "outs": [
      "result"
    ]
  },
  "qcos.gate": {
    "kind": "gate",
    "ins": [
      "op",
      "args"
    ],
    "outs": [
      "result"
    ]
  },
  "qcos.zone0": {
    "kind": "gate",
    "ins": [
      "intent"
    ],
    "outs": [
      "result"
    ]
  },
  "qcos.boot": {
    "kind": "pure",
    "ins": [],
    "outs": [
      "result"
    ]
  },
  "qcos.read": {
    "kind": "resident",
    "ins": [
      "key"
    ],
    "outs": [
      "result"
    ]
  },
  "qcos.snapshot": {
    "kind": "resident",
    "ins": [],
    "outs": [
      "result"
    ]
  },
  "qcos.provenance": {
    "kind": "resident",
    "ins": [],
    "outs": [
      "result"
    ]
  },
  "qcos.caps": {
    "kind": "resident",
    "ins": [],
    "outs": [
      "result"
    ]
  },
  "qcos.claim": {
    "kind": "resident",
    "ins": [
      "id"
    ],
    "outs": [
      "result"
    ]
  },
  "qcos.complete": {
    "kind": "resident",
    "ins": [
      "id",
      "status"
    ],
    "outs": [
      "result"
    ]
  },
  "qcos.lower": {
    "kind": "pure",
    "ins": [
      "want",
      "key",
      "value",
      "target"
    ],
    "outs": [
      "result"
    ]
  },
  "qcos.cost": {
    "kind": "pure",
    "ins": [
      "cir"
    ],
    "outs": [
      "result"
    ]
  },
  "qcos.shape": {
    "kind": "resident",
    "ins": [
      "topo",
      "n"
    ],
    "outs": [
      "result"
    ]
  },
  "core.methods": {
    "kind": "pure",
    "ins": [],
    "outs": [
      "result"
    ]
  },
  "gen.topics": {
    "kind": "pure",
    "ins": [],
    "outs": [
      "result"
    ]
  },
  "gen.templates": {
    "kind": "pure",
    "ins": [],
    "outs": [
      "result"
    ]
  },
  "gen.demoBank": {
    "kind": "pure",
    "ins": [
      "seed",
      "y0",
      "y1"
    ],
    "outs": [
      "result"
    ]
  },
  "gen.vectors": {
    "kind": "pure",
    "ins": [],
    "outs": [
      "result"
    ]
  },
  "gen.hash32": {
    "kind": "pure",
    "ins": [
      "s"
    ],
    "outs": [
      "result"
    ]
  },
  "gen.makeBatch": {
    "kind": "pure",
    "ins": [
      "items"
    ],
    "outs": [
      "result"
    ]
  }
};

function call(writeLine, method, args) {
  if (!Object.prototype.hasOwnProperty.call(METHODS, method)) {
    throw new Error('unknown method: ' + method);
  }
  const id = ++nextId;
  writeLine(JSON.stringify({ id: id, method: method, args: args || {} }));
  return id;
}

let nextId = 0;
module.exports = { METHODS: METHODS, call: call };
