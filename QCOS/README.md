# QCOS: the source-grounded video system

QCOS aims to turn a teacher's topic and selected source pages into a reviewed,
accurate, visually clear lesson video with minimal repetitive setup. The
system should work offline, keep the teacher in control of factual claims, and
make every equation, citation, scene, and output reproducible.

## What exists and what does not

This repository is in a staged rebuild. The runnable core is currently C++,
the video factory is mainly Python, and its production route uses external
media packages. The Lisp, Rust, and Fortran programs remain small sidecars:
the planner selects symbolic lesson beats, the Rust renderer writes a static
source-map SVG and deterministic raw frames from QCS1 scenes, and Fortran
supplies bounded projectile and oscillator samples. The Rust crate now also
exposes reusable frame-timing, easing, and path-sampling primitives. Together
they support two narrow physics previews with procedural sound, not a complete
video production system.

The first additive C17 slices are in `core/c17/`: fixed-capacity
rectangle/circle/line/arrow records, validated timing and normalized
geometry, integer-only deterministic position sampling, and a small media
demo. Lines and arrows use their bounded reveal interval to animate from
start to end, so axes, vectors, and piecewise curves can share the same
versioned scene contract. The demo uses the scene contract to draw 320x180
frames and packages them with a generated 440 Hz, mono 16-bit PCM tone in an
uncompressed AVI. It uses only C17 and the C standard library; the output can
be played by software that supports uncompressed AVI. Build and verify it
with:

```bash
make -f Makefile.mk test-c17 test-media
make -f Makefile.mk demo-video
```

The demo is an initial media-output witness, not a narrated lesson renderer.
It does not provide MP4, text/equation scene objects, or speech. The separate
local book-intake path below supports several text-bearing formats.
The Rust `QCS1` reader now renders rectangles, circles, lines, and arrows in
the fixed 480x270 preview profile; circles and rectangles can move, while
lines/arrows can reveal over a bounded interval. A curve or field line can be
encoded as connected line objects. The C scene contract has a versioned
little-endian encoder that writes to caller-owned storage and refuses short
buffers without partial output. This is a reusable primitive foundation, not
yet a general-purpose lesson renderer or a claim that arbitrary physics
lessons are supported.

An initial C17 Machine IR contract is available in
[`core/c17/machine_ir.h`](../core/c17/machine_ir.h). QMIR v1 is a fixed-capacity
integer instruction program with 16 registers and at most 64 instructions;
it supports constants, add/subtract/multiply, move, and return. Validation
rejects malformed or uninitialized register use, execution reports signed
32-bit overflow, and its explicit little-endian wire encoding is independent
of native struct layout; `qcos_mir_execute_wire` accepts those bytes directly,
so frontend bindings need not mirror C struct layout. It uses no dynamic
allocation. The Rust sidecar has a matching fixed-array builder, validator,
and encoder in
[`machine_ir.rs`](../graphics/rust/src/machine_ir.rs); its example emits a bounded
wire program that the C17 tests execute directly. This proves one frontend
boundary, not a complete ISA, a replacement for the current C++ command core,
or integration into the animation-preview path. Run its conformance tests with
`make -f Makefile.mk test-mir`.

The local book adapter extracts bounded, source-addressable text from PDF,
EPUB, UTF-8 TXT, and Markdown. It does not OCR scanned pages or semantically
search the corpus. An author-provided script can be narrated locally with
eSpeak NG/eSpeak and rendered through the Rust QCS1 renderer into a
self-contained, uncompressed 10-second AVI draft. This narrow route is not a
complete scene/animation library, a reviewed narration system, or reviewed
multi-topic MP4 production. Its fixed 480x270/12-fps profile and ASCII title
limit are preview constraints. The production pipeline remains in place until
replacements are implemented and verified; no dependency is removed merely to
make a manifest look smaller.

## Multi-language physics previews

The bounded ideal-projectile and simple-harmonic-oscillator slices each produce
a 10-second MP4 preview with original procedural ambience and synchronized
sound cues. They are reproducible engineering demos, not reviewed or
publish-ready lessons: they have no narration or source citations, and their
manifests mark them `UNREVIEWED PREVIEW`. Generate the default projectile demo
with:

```bash
make -f Makefile.mk projectile-preview
```

The pipeline uses the C++ core through the C# client preflight, Common Lisp
lesson beats, Fortran numerical samples cross-checked against an independent
Python reference, the C17 scene validator/QCS1 encoder, Rust animation
crate/raw-frame renderer, the project's seeded procedural sound-design/
soundscape modules, and FFmpeg for MP4 packaging. It writes
`build/video/projectile-preview.mp4` and a matching
`.manifest.json` with audio/video stream checks and a soundtrack digest.
Override the default speed, angle, gravity, or destination
with `python3 tools/projectile_video.py --help` (speed is bounded to
`0 < speed <= 1000 m/s`, `0 < angle < 90 degrees`, and
`0.1 <= gravity <= 100 m/s²`).
For a compact reusable input, edit
[`examples/animations/projectile.json`](../examples/animations/projectile.json)
and run:

```bash
make -f Makefile.mk projectile-preview \
  ANIMATION_INPUT=examples/animations/projectile.json
```

The projectile input contains a short title and three projectile values. To
render simple harmonic motion, use
[`examples/animations/harmonic-oscillator.json`](../examples/animations/harmonic-oscillator.json):

```bash
make -f Makefile.mk projectile-preview \
  ANIMATION_INPUT=examples/animations/harmonic-oscillator.json \
  ANIMATION_OUTPUT=build/video/harmonic-oscillator-preview.mp4
```

Its model-specific input uses a title, amplitude, and frequency. Both previews
use Lisp-authored motion phases, Rust keyframe sampling, and Fortran-generated
bounded samples; projectile motion also checks an apex position/velocity
witness. They remain bounded demonstrations, not a general lesson or animation
editor. Since the Make target uses the same default output path for both,
set `ANIMATION_OUTPUT` to distinct paths when keeping both renders.
Required local tools are a C and C++ compiler, .NET SDK, SBCL, gfortran, Cargo,
FFmpeg, and FFprobe; missing tools are reported explicitly and the command
does not claim to have rendered a video. A Linux build environment with a
GCC/Clang-style shared-library compiler is required for the C scene validator.
Existing PDF authoring-pack behavior remains separate.

On Ubuntu 24.04, install the system packages and stable Rust toolchain used by
the native CI job:

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
  build-essential ffmpeg gfortran sbcl

if ! command -v rustup >/dev/null 2>&1; then
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | \
    sh -s -- -y --profile minimal
  . "$HOME/.cargo/env"
fi
rustup toolchain install stable --profile minimal
rustup default stable
```

Install the .NET 8 SDK using [Microsoft's Ubuntu instructions](https://learn.microsoft.com/dotnet/core/install/linux-ubuntu-install)
if `dotnet --version` is unavailable. Then run the preview command above. These
steps only enable the engineering preview; they do not add narration, citations,
teacher review, or production-quality lesson output.

Run the reusable Rust animation-library unit tests with
`make -f Makefile.mk test-animation`.
The current library API lives in `graphics/rust/src/animation.rs`;
it includes a frame clock, bounded easing, and animated polyline sampling.
Run its soundtrack integration and determinism checks with
`python3 -m unittest discover -s tests -p 'test_projectile_video.py'`.

For the planned input contract, evidence and review gates, original
multi-language animation-library milestones, and optional Google Cloud batch
execution, see [the lesson-to-video workflow](../docs/VIDEO_WORKFLOW.md).
Those capabilities are a target design; they are not claims about the current
physics previews.

The authored lesson pipeline also writes a planning-only
`work_time_matrix.json` with deterministic millisecond scene boundaries and
explicit engine-adapter statuses. It also writes
`unified_space_time_matrix.json`, a dependency-free five-axis presentation
path with separate workflow-order lanes. Physical time is not modeled;
imaginary time is symbolic only, and quaternion, octonion, and complex Hilbert
examples are explicitly illustrative. RTM exact-alias resolution is recorded
and hash-linked when the topic route is used; direct requests leave it
`not_recorded`. The standalone MTM/VTM/PTM/FTM bundles remain uninvoked, and
the draft remains unapproved.

Lesson packages also include a draft-only `source_evidence.json` receipt.
When a source has an attached PDF, EPUB, TXT, or Markdown file, the receipt
records the bounded selected pages and text digests. It does not verify claim
meaning, quote accuracy, reuse rights, or human approval. Sources with only a
locator remain explicitly `locator_only`.

The pipeline also writes `claim_verification.json`, a structural,
pending-only VTM handoff. It records segment-to-source links and reasons each
claim remains `PENDING`; narration is not parsed into propositions, and the
receipt cannot promote a claim. This QCOS adapter does not invoke the
domain-specific standalone VTM verdict machine.

`atsw_matrix.json` projects the workflow stages, presentation intervals,
visual scene coordinates, and ordered presentation path into an ATSW-shaped
planning artifact. It is not a physics model: physical action/time, field
volume, observer worldlines, null geometry, and conservation remain
unmodeled. See the [Saem Unified bundle capability inventory](../docs/SAEM_UNIFIED_BUNDLE_CAPABILITIES.md)
for extracted capabilities and the video migration crosswalk.

## Product architecture

```text
Teacher + source material
  -> bounded C17 core: validate, compute, cite, record
  -> Lisp lesson/scene plan
  -> Fortran numerical witnesses where appropriate
  -> Rust graphics and animation
  -> reviewed media package and provenance receipt
```

### C17 core

The core owns deterministic decisions: bounded input validation, arithmetic
and domain invariants, scene-plan validation, source references, and
append-only receipts. It must not depend on a model, media renderer, PDF
library, operating-system daemon, or user interface. The existing
`core/src/` C++ implementation is migration material and must not be confused
with the intended C17 core.

Core contracts:

- Fixed limits; refusal on overflow instead of silent truncation or growth.
- Exact integer/rational arithmetic where the domain permits it; explicit
  rounding policy where pixels or time require approximation.
- Same accepted input produces the same scene IR and receipt.
- Every factual teaching claim retains its source/page or a named
  independently checked derivation.
- No invented narration, silently skipped validation, or success-shaped
  fallback.

### Rust graphics library

Build an original, scene-based animation library rather than wrapping Manim.
The first surface should be deliberately small: canvas, coordinate systems,
lines, paths, circles, rectangles, labels, transforms, keyframes, easing,
layers, and deterministic frame timing. Text, fonts, rasterization, audio,
and codecs each need explicit ownership and dependency decisions.

The renderer consumes a versioned scene description. It does not decide
physics, edit claims, or change citations. Start with inspectable vector
output and frame witnesses; add a video container/codec only after the output
and portability requirements are settled.

### Lisp lesson planner

Lisp owns deterministic symbolic structure: opening question, model,
derivation, worked example, visual explanation, recap, and checks for
missing beats. It may select and rearrange reviewed material; it may not
assert a fact without evidence or turn into an unbounded autonomous agent.

### Fortran mathematics

Fortran modules provide selected numerical algorithms, not policy. Define
input units, ranges, tolerances, and failure behavior for each routine.
Cross-check every result against exact identities, closed-form cases, or a
separate implementation before its values enter a video.

### Source material and external systems

PDF text is evidence, not narration. Preserve document hash, page number, and
the exact excerpt used. Scanned pages are not readable without OCR; OCR output
must be labeled uncertain and reviewed. Model providers, if ever enabled,
remain replaceable and untrusted services, never part of the C core.

The core and renderer target no third-party runtime packages. The selected
practical boundary permits an operating-system-provided encoder only for
final media packaging; it cannot change claims, scene values, or receipts.
General PDF compression, speech synthesis, and fonts remain separate native
engineering problems. Keep the present route until replacements pass
end-to-end tests, and record platform/toolchain requirements honestly.

## Open Math Harness capability reuse

The imported harness is an application-level capability microkernel, not an
educational video engine and not a host-kernel replacement. Its useful
mechanisms and the capabilities that should remain outside QCOS's core are
mapped in [CAPABILITIES.md](CAPABILITIES.md). Its upstream README explicitly
warns that the full runtime currently depends on its deployment environment.
Preserve its license and notice files; translate only the requirements that
fit QCOS rather than copying the runtime wholesale.

## Small, readable repository target

Consolidation should converge toward a few product-owned areas:

```text
core/       C17 kernel and public C API
graphics/   Rust scene and animation library
planner/    Lisp lesson rules and scene plans
math/       Fortran routines and numerical witnesses
library/    source books and citation indexes
tests/      cross-language and end-to-end witnesses
tools/      thin build, migration, and validation commands
docs/       vision, architecture, capability map, and status
```

This is the destination, not today's file layout. Existing paths are left
alone until move maps, imports, build commands, test fixtures, and generated
files have been updated together. The imported source remains isolated and
licensed; it is not mixed into product code.

## Migration order

1. Record the current capabilities and preserve a working baseline.
2. Define the C17 lesson/scene contract and test its bounds and receipts.
3. Implement and test a native Rust vector/animation renderer against fixed
   scenes and frame-level witnesses.
4. Make Lisp plans and Fortran values conform to that contract.
5. Replace PDF parsing, speech, and video encoding one boundary at a time;
   preserve citations and review gates.
6. Produce and inspect an actual complete video before removing the legacy
   pipeline or its dependencies.

An intermediate demo is not a completed video factory. Each milestone must
name its outputs, toolchain requirements, tests, known limitations, and the
next replacement boundary.
