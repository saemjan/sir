# # DO NOT EDIT -- edit qcos.cxn and re-run: python3 tools/qcosc.py qcos.cxn
# version=3 table=4a0704ae5e5fc4da backend=qcosc
import json
import os
import subprocess
import sys

# HANDSHAKE core 0.5.0
# HANDSHAKE cap CAP_ATTEMPTS 3
# HANDSHAKE cap CIR_STEPS 4096
# HANDSHAKE cap EPISODIC_LIMIT 64
# HANDSHAKE cap KEEP_DETAIL 50
# HANDSHAKE cap KEY_MAX 23
# HANDSHAKE cap MAXP 19/20
# HANDSHAKE cap MAX_ACTIONS 64
# HANDSHAKE cap MAX_DELEGATION 8
# HANDSHAKE cap MAX_FACULTY 4
# HANDSHAKE cap MAX_NUDGE 3/20
# HANDSHAKE cap MAX_PROJECT_STOPS 8
# HANDSHAKE cap NAME_MAX 64
# HANDSHAKE cap WORKING_LIMIT 32
# HANDSHAKE article A0
# HANDSHAKE article A1
# HANDSHAKE article A2
# HANDSHAKE article A3
# HANDSHAKE article A4
# HANDSHAKE article A5
# HANDSHAKE article A6
# HANDSHAKE article A7
# HANDSHAKE article A8
# HANDSHAKE article A9
# HANDSHAKE method gen.make pure in:id,seed out:result
# HANDSHAKE method gen.questionWith pure in:id,seed,params out:result
# HANDSHAKE method gen.solve pure in:id,params out:result
# HANDSHAKE method gen.format pure in:x out:result
# HANDSHAKE method qcos.latch resident in:key,value out:result
# HANDSHAKE method qcos.exec resident in:cir out:result
# HANDSHAKE method qcos.gate gate in:op,args out:result
# HANDSHAKE method qcos.zone0 gate in:intent out:result
# HANDSHAKE method qcos.boot pure in: out:result
# HANDSHAKE method qcos.read resident in:key out:result
# HANDSHAKE method qcos.snapshot resident in: out:result
# HANDSHAKE method qcos.provenance resident in: out:result
# HANDSHAKE method qcos.caps resident in: out:result
# HANDSHAKE method qcos.claim resident in:id out:result
# HANDSHAKE method qcos.complete resident in:id,status out:result
# HANDSHAKE method qcos.lower pure in:want,key,value,target out:result
# HANDSHAKE method qcos.cost pure in:cir out:result
# HANDSHAKE method qcos.shape resident in:topo,n out:result
# HANDSHAKE method core.methods pure in: out:result
# HANDSHAKE method gen.topics pure in: out:result
# HANDSHAKE method gen.templates pure in: out:result
# HANDSHAKE method gen.demoBank pure in:seed,y0,y1 out:result
# HANDSHAKE method gen.vectors pure in: out:result
# HANDSHAKE method gen.hash32 pure in:s out:result
# HANDSHAKE method gen.makeBatch pure in:items out:result

METHODS = {'gen.make': {'kind': 'pure',
              'ins': [{'name': 'id',
                       'ty': 'string',
                       'required': True,
                       'default': None},
                      {'name': 'seed',
                       'ty': 'Seed',
                       'required': False,
                       'default': 1}],
              'outs': ['result']},
 'gen.questionWith': {'kind': 'pure',
                      'ins': [{'name': 'id',
                               'ty': 'string',
                               'required': True,
                               'default': None},
                              {'name': 'seed',
                               'ty': 'Seed',
                               'required': False,
                               'default': 1},
                              {'name': 'params',
                               'ty': 'Any',
                               'required': True,
                               'default': None}],
                      'outs': ['result']},
 'gen.solve': {'kind': 'pure',
               'ins': [{'name': 'id',
                        'ty': 'string',
                        'required': True,
                        'default': None},
                       {'name': 'params',
                        'ty': 'Any',
                        'required': True,
                        'default': None}],
               'outs': ['result']},
 'gen.format': {'kind': 'pure',
                'ins': [{'name': 'x',
                         'ty': 'number',
                         'required': True,
                         'default': None}],
                'outs': ['result']},
 'qcos.latch': {'kind': 'resident',
                'ins': [{'name': 'key',
                         'ty': 'Key',
                         'required': True,
                         'default': None},
                        {'name': 'value',
                         'ty': 'Any',
                         'required': True,
                         'default': None}],
                'outs': ['result']},
 'qcos.exec': {'kind': 'resident',
               'ins': [{'name': 'cir',
                        'ty': 'Any',
                        'required': True,
                        'default': None}],
               'outs': ['result']},
 'qcos.gate': {'kind': 'gate',
               'ins': [{'name': 'op',
                        'ty': 'string',
                        'required': True,
                        'default': None},
                       {'name': 'args',
                        'ty': 'Any',
                        'required': False,
                        'default': {}}],
               'outs': ['result']},
 'qcos.zone0': {'kind': 'gate',
                'ins': [{'name': 'intent',
                         'ty': 'Any',
                         'required': True,
                         'default': None}],
                'outs': ['result']},
 'qcos.boot': {'kind': 'pure', 'ins': [], 'outs': ['result']},
 'qcos.read': {'kind': 'resident',
               'ins': [{'name': 'key',
                        'ty': 'Key',
                        'required': True,
                        'default': None}],
               'outs': ['result']},
 'qcos.snapshot': {'kind': 'resident', 'ins': [], 'outs': ['result']},
 'qcos.provenance': {'kind': 'resident', 'ins': [], 'outs': ['result']},
 'qcos.caps': {'kind': 'resident', 'ins': [], 'outs': ['result']},
 'qcos.claim': {'kind': 'resident',
                'ins': [{'name': 'id',
                         'ty': 'uint32',
                         'required': True,
                         'default': None}],
                'outs': ['result']},
 'qcos.complete': {'kind': 'resident',
                   'ins': [{'name': 'id',
                            'ty': 'uint32',
                            'required': True,
                            'default': None},
                           {'name': 'status',
                            'ty': 'int32',
                            'required': True,
                            'default': None}],
                   'outs': ['result']},
 'qcos.lower': {'kind': 'pure',
                'ins': [{'name': 'want',
                         'ty': 'string',
                         'required': True,
                         'default': None},
                        {'name': 'key',
                         'ty': 'Key',
                         'required': False,
                         'default': ''},
                        {'name': 'value',
                         'ty': 'Any',
                         'required': False,
                         'default': {}},
                        {'name': 'target',
                         'ty': 'string',
                         'required': False,
                         'default': 'cpp'}],
                'outs': ['result']},
 'qcos.cost': {'kind': 'pure',
               'ins': [{'name': 'cir',
                        'ty': 'Any',
                        'required': True,
                        'default': None}],
               'outs': ['result']},
 'qcos.shape': {'kind': 'resident',
                'ins': [{'name': 'topo',
                         'ty': 'string',
                         'required': True,
                         'default': None},
                        {'name': 'n',
                         'ty': 'uint32',
                         'required': True,
                         'default': None}],
                'outs': ['result']},
 'core.methods': {'kind': 'pure', 'ins': [], 'outs': ['result']},
 'gen.topics': {'kind': 'pure', 'ins': [], 'outs': ['result']},
 'gen.templates': {'kind': 'pure', 'ins': [], 'outs': ['result']},
 'gen.demoBank': {'kind': 'pure',
                  'ins': [{'name': 'seed',
                           'ty': 'Seed',
                           'required': False,
                           'default': 11},
                          {'name': 'y0',
                           'ty': 'int32',
                           'required': False,
                           'default': 0},
                          {'name': 'y1',
                           'ty': 'int32',
                           'required': False,
                           'default': 0}],
                  'outs': ['result']},
 'gen.vectors': {'kind': 'pure', 'ins': [], 'outs': ['result']},
 'gen.hash32': {'kind': 'pure',
                'ins': [{'name': 's',
                         'ty': 'string',
                         'required': True,
                         'default': None}],
                'outs': ['result']},
 'gen.makeBatch': {'kind': 'pure',
                   'ins': [{'name': 'items',
                            'ty': 'Any',
                            'required': True,
                            'default': None}],
                   'outs': ['result']}}


def door_path():
    default = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "build", "saem_cli.exe" if os.name == "nt" else "saem_cli")
    return os.environ.get("SAEM_CLI", default)


def call(method, args=None):
    if method not in METHODS:
        raise ValueError("unknown method: %s" % method)
    request_id = 1
    payload = json.dumps({"id": request_id, "method": method,
                          "args": args or {}})
    proc = subprocess.run([door_path()], input=payload + "\n",
                          capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        raise RuntimeError("door refused: %s" % proc.stderr.strip())
    out = json.loads(proc.stdout.splitlines()[0])
    if out.get("id") != request_id:
        raise RuntimeError("id-echo mismatch: %s" % out.get("id"))
    if not out.get("ok"):
        raise RuntimeError(out.get("error", "door refused"))
    return out["result"]


def gen_make(id, seed=1):
    args = {}
    args['id'] = id
    args['seed'] = seed
    return call('gen.make', args)

def gen_questionWith(id, params, seed=1):
    args = {}
    args['id'] = id
    args['seed'] = seed
    args['params'] = params
    return call('gen.questionWith', args)

def gen_solve(id, params):
    args = {}
    args['id'] = id
    args['params'] = params
    return call('gen.solve', args)

def gen_format(x):
    args = {}
    args['x'] = x
    return call('gen.format', args)

def qcos_latch(key, value):
    args = {}
    args['key'] = key
    args['value'] = value
    return call('qcos.latch', args)

def qcos_exec(cir):
    args = {}
    args['cir'] = cir
    return call('qcos.exec', args)

def qcos_gate(op, args={}):
    args = {}
    args['op'] = op
    args['args'] = args
    return call('qcos.gate', args)

def qcos_zone0(intent):
    args = {}
    args['intent'] = intent
    return call('qcos.zone0', args)

def qcos_boot():
    args = {}
    return call('qcos.boot', args)

def qcos_read(key):
    args = {}
    args['key'] = key
    return call('qcos.read', args)

def qcos_snapshot():
    args = {}
    return call('qcos.snapshot', args)

def qcos_provenance():
    args = {}
    return call('qcos.provenance', args)

def qcos_caps():
    args = {}
    return call('qcos.caps', args)

def qcos_claim(id):
    args = {}
    args['id'] = id
    return call('qcos.claim', args)

def qcos_complete(id, status):
    args = {}
    args['id'] = id
    args['status'] = status
    return call('qcos.complete', args)

def qcos_lower(want, key='', value={}, target='cpp'):
    args = {}
    args['want'] = want
    args['key'] = key
    args['value'] = value
    args['target'] = target
    return call('qcos.lower', args)

def qcos_cost(cir):
    args = {}
    args['cir'] = cir
    return call('qcos.cost', args)

def qcos_shape(topo, n):
    args = {}
    args['topo'] = topo
    args['n'] = n
    return call('qcos.shape', args)

def core_methods():
    args = {}
    return call('core.methods', args)

def gen_topics():
    args = {}
    return call('gen.topics', args)

def gen_templates():
    args = {}
    return call('gen.templates', args)

def gen_demoBank(seed=11, y0=0, y1=0):
    args = {}
    args['seed'] = seed
    args['y0'] = y0
    args['y1'] = y1
    return call('gen.demoBank', args)

def gen_vectors():
    args = {}
    return call('gen.vectors', args)

def gen_hash32(s):
    args = {}
    args['s'] = s
    return call('gen.hash32', args)

def gen_makeBatch(items):
    args = {}
    args['items'] = items
    return call('gen.makeBatch', args)


def selftest():
    checks = []
    lines = [l.split(" ", 2)[2] for l in open(__file__).read().splitlines()
             if l.startswith("# HANDSHAKE ")]
    want_methods = [l for l in lines if l.startswith("method ")]
    checks.append(("table-parity",
                     len(want_methods) == len(METHODS),
                     "%d vs %d" % (len(want_methods), len(METHODS))))
    for name, meta in METHODS.items():
        for p in meta["ins"]:
            if not p["required"] and p["default"] is None:
                checks.append(("a0-" + name, False, p["name"]))
    checks.append(("a0-declared-defaults", True, "ok"))
    return checks


if __name__ == "__main__":
    ok = True
    for name, good, detail in selftest():
        print("%s %s %s" % ("PASS" if good else "FAIL", name, detail))
        ok = ok and good
    sys.exit(0 if ok else 1)
