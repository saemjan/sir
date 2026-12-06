# Latest QCOS video-workflow handoff — 2026-12-06

- Added a draft-only `source_evidence.json` receipt to lesson review packages.
  It records source identity, selected bounded pages, page text digests, and
  explicit non-claims for claim meaning, quote verification, reuse rights,
  and approval.
- Added `lesson_scene_handoff.json` schema v1 to lesson review packages. It
  binds WTM presentation intervals to authored beat IDs, visual definitions,
  source IDs, and narration digests without duplicating narration text.
  Pipeline receipt and review HTML link/hash the handoff.
- Added an opt-in consumer, `tools/projectile_video.py --lesson-handoff`.
  It validates the handoff and maps presentation durations into 16
  phase slots (at least one per beat, largest-remainder weighting for the
  remainder) for the existing fixed 10-second Rust preview. C17/QCS1 geometry
  remains physics-generated; narration and captions are not consumed, and
  physical model time stays separate.
- Verified: 5 preview-adapter, 3 handoff, 11 lesson-pipeline, 4 WTM, 7
  curated-topic, and 15 preview tests pass (3 skipped because gfortran is
  unavailable); Python compilation and `git diff --check` pass. No Rust
  renderer code changed. End-to-end preview rendering remains unverified
  because SBCL, gfortran, Cargo, FFmpeg, and FFprobe are unavailable.
- Prepared the simple one-topic render path: `setup-video` now installs into
  the configured `VIDEO_ENV`, and `topic-video-render` uses that same
  environment, rejects a missing topic, and prints the packaged MP4/review
  paths after success. The root README documents review-only and rendered
  routes. The local Manim/XTTS environment is not installed here, so no
  narrated video has been generated.
- Lesson sources now accept an optional `page_selection` field. Attached
  PDF/EPUB/TXT/Markdown sources are extracted through the existing bounded
  source adapter; sources without attached files remain `locator_only`.
- The work-time matrix now reports FTM as `integrated_draft_only` when the
  evidence receipt is present. The QCOS VTM handoff validates record structure
  and hashes segment/source links, but emits only `PENDING`; no stage makes a
  factual or approval verdict. The standalone VTM verdict machine is not
  invoked.
- Review packages include `claim_verification.json`, with pending status and
  unresolved page/claim mapping reasons visible in `review.html`.
- Added `atsw_matrix.json`, a planning-only projection of validated workflow
  stages, presentation intervals, scene coordinates, and the ordered lesson
  path. Physical action/time, field volume, observer worldlines, and
  conservation remain explicitly unmodeled. The review HTML links the artifact
  and the pipeline receipt hashes it.
- Extended the exact projectile-model witness to validate bounded speed,
  launch-angle, and gravity inputs, and check the launch-speed identity
  symbolically alongside horizontal and vertical finite differences. It uses
  an assumed SI convention not encoded in input metadata; no numerical trig
  or renderer comparison is performed. Narration claims and physical
  assumptions remain unverified; claim verdicts remain `PENDING`.
- Added an exact 90-degree vertical-launch return-to-height boundary check
  using the input speed and gravity, under explicit equal-height,
  constant-gravity, no-drag assumptions.
- Added a shared physics-sample/animation-frame contract used by both the
  witness and Rust/QCS1 preview orchestration: 60 endpoint-inclusive physics
  samples map to 120 frames at 12 fps. Physical flight and animation time are
  explicitly separate.
- Added ideal projectile motion as a curated RTM topic. A single topic alias
  now resolves to its authored lesson request and emits the same source,
  pending-claim, timing, math-witness, and provenance review artifacts.
- Bound a valid projectile witness to the WTM MTM stage. Other lessons still
  report MTM `not_integrated`; claim verdicts remain pending.
- Verified: five projectile-witness tests, eleven lesson-pipeline tests, four
  work-time-matrix tests, six topic-route tests, and fifteen projectile-preview
  tests pass (three skipped because gfortran is unavailable), along with
  Python compilation and `git diff --check`. The full native preview could not
  be run because SBCL, gfortran, Cargo, FFmpeg, and FFprobe are unavailable.
- Added
  [`SAEM_UNIFIED_BUNDLE_CAPABILITIES.md`](SAEM_UNIFIED_BUNDLE_CAPABILITIES.md),
  an inventory of the intact 199-entry source snapshot, its current video
  crosswalk, and the bundle-retirement gate. The snapshot remains in place.
- Next: provision the documented local render environment on a capable host,
  render a curated topic, and review the MP4, QA receipt, evidence, and
  pending claims together. Keep the C17 kernel as validator/journal boundary—
  not a media renderer—and keep claim-to-page attestations pending until
  their contract is explicit.

## Previous handoff — 2026-12-05

- Added a planning-only `work_time_matrix.json` to lesson review packages.
  One integer-millisecond allocator now supplies the CSV beat starts, estimated
  captions, and timeline artifact; every interval is contiguous and the final
  boundary equals the requested duration.
- Added a dependency-free `unified_space_time_matrix.json` with scene,
  presentation-time, and lesson-order axes; explicit engine-status lanes; and
  illustrative quaternion, octonion, and complex Hilbert channels. It labels
  physical time as unmodeled and imaginary time as symbolic, not a physical
  trajectory or engine receipt.
- The matrix records engine dependencies and explicitly marks FTM, VTM, MTM,
  Lisp, and the authored-lesson C17 scene gate as `not_integrated`. RTM
  exact-alias resolution is hashed into topic-route packages; direct requests
  show `not_recorded`. PTM is currently `not_requested` because request schema
  v1 has no program-trace input. Neither matrix is a claim verdict or approval
  and draft rendering is unchanged.
- Verified: 3 work-time-matrix, 6 unified-matrix, 7 lesson-request,
  10 lesson-pipeline, and 4 topic-route tests pass; changed Python modules
  compile. The render path reports missing Manim in this environment, so no
  video was rendered.
- The source bundle was not generated: `tools/pack.py` currently traverses
  `book/` and `QCOS/third_party/`, so it would include local book/upstream
  material despite its source-only description. Fix the bundle exclusions
  before using it as a shareable project snapshot.
- Historical next step: define the source-page/evidence adapter before wiring
  any engine bundle into the lesson path. The Faraday page locator and rights
  review remain open.

# Saem Unified (sir): status and handoff

Read this first, every session. It exists so no work burst re-orients from
scratch: read this, run the resume commands, continue at the named step.
Law lives in VISION.md / README.md / OS.md / qcos.cxn. **This file holds only
volatile state** (step pointer, debts, next action) — by §14 it must never
restate law; if it ever contradicts VISION.md, VISION.md wins and this file
is amended with a §24 log entry.

Last updated: 2026-10-28 (compass landed; step 3–4 code delivered; VISION.md v2.1 patched)
Authoritative live state: `python3 tools/where.py` — it asks the doors and
reads the ledger, so it cannot go stale the way this table can.

## The ask (unchanged since 2026-10-01)
See VISION.md §1: witnessed physics/maths teaching videos now (Phase 1),
parallel ed-tech team next (Phase 2), QCOS on 4+1 RISC-V last (Phase 3).
Immutable core in C/C++/C#; Python is orchestration edge only.

## Architecture (decided, do not reopen)
See VISION.md §3–§8 and OS.md §13–§14. One breath: reference/src/*.js are the
rulers (SPEC, dev-only, never shipped) | core/src is a C17/C++17 one-door JSON
core | saem/ is a stdlib-only Python edge | SaemQcos/ is the C# facade | all
four tongues are emitted by tools/qcosc from qcos.cxn | determinism via seeded
RNG, no clocks in core, -ffp-contract=off -fno-fast-math.

## State snapshot (convenience only — where.py is authoritative)
| Piece | Status |
|---|---|
| gen-3 upgrades: engines, gates, tools, bots, bridges, bench | DONE 2026-10-27 |
| Constitution docs: README/VISION/OS + CONTEXT_ANCHOR merge | DONE 2026-10-27 |
| §21 step 1 — canon artifacts | unwitnessed (user ran, exit lines pending) |
| §21 step 2 — reference/src rulers | BLOCKED on input (needs gen.cpp + ef.hpp + cos.hpp) |
| §21 steps 3–4 — corpus + hygiene | CODE DELIVERED 2026-10-28, pending commit |
| §21 steps 5–27 | queued, in order |
| Resume compass (where.py + STATUS.md) | LANDED 2026-10-28 |

## Open debts (priced, expiring — never hidden)
- parity_line exits 2 (rulers absent) → cured by step 2.
- qcos.schema.json + generated bindings uncommitted → cured by step 1 commit.
- 13 deferred methods expire 2026-12-31 → cure = cos.js constitution hash + papers scope doc.

## Next action (2026-10-29)
User: run `python3 tools/where.py` to confirm compass state; paste step 1's
`[qcosc] in sync…` line + `exit=0` (or say "not run, do it now"); paste
`core/src/gen.cpp`, `core/src/ef.hpp`, `core/src/cos.hpp` (or `ls reference/src`
output if it exists locally).
Assistant: witness step 1; deliver the four JS ruler files with --selftest;
close step 2; update this file and the ledger.
Phase G queued after step 14; COMPILER.md landed v1. 

## Resume commands
python3 tools/where.py
python3 tools/where.py --diff
python3 tools/ledger.py verify
# then say "continue" and the next step's files land.
