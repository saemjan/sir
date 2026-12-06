# Saem Unified bundle: capability extraction and video-pipeline crosswalk

This is a capability-level inventory of the intact source snapshot at
[`QCOS/saem-unified-bundle.py`](../QCOS/saem-unified-bundle.py), read as data.
It is not a claim that every bundled design is implemented or appropriate for
QCOS Video.

## Snapshot identity

- The intact file contains 199 entries: 55 `core/`, 18 `docs/`, 11
  `reference/`, 8 `tools/`, 2 `tests/`, 104 `third_party/`, and one root
  Makefile. All 199 paths exist in the current checkout; 181 match the bundle
  byte-for-byte and 18 have newer/different local contents.
- The snapshot's embedded `docs/STATUS.md` is dated 2026-11-01. It is an
  older project snapshot, not the current status for the video workflow.
- The more recently named
  [`saemsir/saem-unified-bundle.py`](../saemsir/saem-unified-bundle.py) is
  currently only two bytes and contains no extractable bundle data.
- The ATSW specification is not implemented in the intact bundle. The
  current order and the carefully qualified derived interpretation are in
  [`saemsir/STANDING_ORDERS.md`](../saemsir/STANDING_ORDERS.md) and
  [`saemsir/INSTRUCTIONS_2026-11-29.md`](../saemsir/INSTRUCTIONS_2026-11-29.md).

## Capabilities represented

| Area | Capability in the bundle | Maturity and boundary |
|---|---|---|
| C17 kernel shell | Caller-owned, fixed-size state; zero heap; no writable global state; one public door; C ABI-friendly opaque handles | Implemented and tested by the bundle's C17 gates. It is not the Video route's orchestration API. |
| Input gate | Strict UTF-8/JSON representation checks, bounded nesting and length, visible-text checks, method allowlist | Rejects malformed representations; it does not decide the meaning or truth of content. |
| State and resources | 32 working registers, 64-slot episodic ring, fixed pool, generation-bearing handles, stale/double-free detection, pins/LRU | Bounded local state; full capacity and stale references fail explicitly. |
| Durable receipts | Caller-provided block-device callbacks, write-ahead redo log, commit block, append-only hash-chained journal, recovery and replay | Tested against torn writes and simulated power loss; finite capacity and rollback limits remain. |
| Integrity and release | SHA-256, HMAC, constant-time comparison, sealed limits/build/method tables, release-time independent seal tool | Software integrity checks are not hardware immutability or a substitute for provisioning a trusted key. |
| Failure lifecycle | Per-request reject, per-method quarantine, whole-core freeze; release/recovery events are journaled before action | Fail-closed lifecycle with explicit restart/reverification boundaries. |
| Concurrency | C11 atomic many-hart profile; separate single-hart profile; cache-line separation, tagged Treiber pool, contention counters | The single-hart profile constrains entry to one control flow. Static object-code checks do not prove execution on hardware. |
| Exact arithmetic | Bounded rational arithmetic in `core/c17/cos_rat.*` | Available in the local core; not yet a numerical witness adapter in the Video lesson route. |
| C++ core/CLI | JSON-line API, deterministic solver/generator, source utilities, command-line bridge | The bundled status calls the Math Brain generator complete; forecast, test machine, COS ports, and Python UI were still listed as future work in that snapshot. |
| Reference engines | JavaScript `gen`, `ef`, `cbt`, and `cos` reference implementations; differential runner and fixtures | Development oracles, not product runtime. Ports must preserve stable ordering, text behavior, and seeded determinism. |
| Build and verification | C17 build gates; compiler, sanitizer, and static binary audits; RISC-V object-code checks; differential tests; hash/seal and progress tools | Verifies bounded local contracts. Missing emulator/hardware is explicitly not an execution witness. |
| Platform architecture | A 4+1 RISC-V proposal, Linux as a replaceable platform layer, callback-based block storage, PMP/Smepmp and atomic-profile constraints | Architecture and object-code evidence, not a deployed QCOS Video runtime. |
| Third-party references | xv6-RISC-V study tree and Open Math Harness license/notice material | Reference material with notices. Do not copy upstream systems wholesale into the video renderer. |

### Capability ideas not implemented by that bundle

The bundle's own status and briefs mark several larger pieces as future work:
Semantic IR (SIR), complete C++ forecast and test-machine/COS ports, a Python
authoring UI, C#/P/Invoke interop, and the Open Math Harness-derived NX
modules. Its file set contains no `cos_atsw` implementation or ATSW design
document. Do not treat a brief, a reference engine, or a proposed RISC-V
deployment as a completed capability.

## Video-pipeline crosswalk

| Bundle mechanism | Video use | Current boundary |
|---|---|---|
| Bounded request parsing and explicit rejection | Lesson request schema and bounded local book extraction | Active Python gates; the C17 core gate is not currently the lesson request entry point. |
| Hashes and deterministic receipts | Hash-link review artifacts and source/evidence identity | Source and claim receipts are draft-only; no append-only core journal is connected. |
| Exact rational library | Future lesson-specific numerical witness | `cos_rat` exists locally but has no adapter in the lesson route. |
| Finite state and fail-closed gates | Preserve named engine status and pending claim outcomes | Work-time and claim receipts are planning/structural only, not engine proof. |
| Solver/reference differential testing | Compare adapters with independent witnesses | Add only where a concrete Video capability is ported; a shared ancestry is not an independent oracle. |
| 4+1 scheduling and atomics | No direct renderer port | Video rendering remains a bounded local pipeline; no multicore kernel or hardware claim is made. |

## ATSW projection currently wired into Video

The lesson package's `atsw_matrix.json` is a projection of already validated
planning records, not the ATSW physics engine:

- **A** records workflow-stage actions and dependency/status metadata, not a
  variational action integral.
- **T** copies Work Time Matrix presentation intervals in milliseconds;
  physical model time is not inferred.
- **S** copies declared visual scene coordinates in scene units; these are not
  imaginary flat spaces or a physical field volume.
- **W** links the lesson's ordered scene/presentation points; it is not an
  observer worldline.
- **V**, null geometry, observer worldlines, action principles, and
  conservation witnesses are marked unmodeled. **M** contains declared,
  unverified equations; **C** contains workflow status only.
- `R` points to the local rational core but is not wired into the video route;
  existing `Q` and `O` demonstrations remain floating-point illustrations;
  `H` is not modeled.

This is the safe first handoff. The next ATSW work must introduce a
human-reviewed mathematical contract and independent exact witnesses before
any physical trajectory, conservation, null-vector, or action claim can be
represented as verified.

## Bundle retirement gate

Keep the intact snapshot until the planned Video adapters have been
independently implemented and tested, the 18 snapshot/local differences are
understood, and the separately stored third-party notices and reference
sources remain available. Deleting the compressed snapshot now would remove a
convenient, hash-checked copy before ATSW or the bundle's other applicable
capabilities have completed migration. This inventory does not authorize
deleting the snapshot.
