# QCOS Video Studio

The local book-intake and narration slice is available; corpus-wide search and
a production renderer remain incomplete.

QCOS Video Studio is an offline-first workspace for turning a subject or a
selected passage from a book into a clear, mathematically careful lesson-video
plan. The long-term goal is a coordinated family of engines—RTM, WTM, FTM,
VTM, MTM, and PTM—with language-specific work assigned to the right part of
the system, then rendered as an elegant visual explanation.

The teaching goal is intuitive and visual: motivate an idea, build it in
small steps, show the mathematics, and check the result against evidence and
independent calculations. Book-derived claims must retain page citations and
rights status. The system must never turn an unreviewed preview into a
published or authoritative lesson.

## What works today

This repository is an active prototype, not yet the complete QCOS family
pipeline:

- The C++ core and C17 scene-contract / Machine IR components are present.
- Lisp produces deterministic lesson beats. Fortran supplies bounded
  projectile and oscillator calculations. Rust contains a small scene and
  animation library and renders bounded scenes through the QCS1 contract.
- Python currently connects much of the authoring, validation, and preview
  workflow. The native language components are not yet interchangeable engine
  adapters.
- The topic-to-video route resolves curated exact aliases to authored lesson
  requests. Faraday induction and ideal projectile motion are currently
  covered. RTM does not yet ingest or search the local book corpus.
- The lesson pipeline can create review artifacts, including citations,
  timing plans, and the illustrative unified space-time matrix. Its WTM output
  is a proposed presentation timeline, not a live scheduler or engine receipt.
- FTM has a draft-only source/page identity receipt, and VTM has a structural
  claim receipt that leaves every claim `PENDING`. Neither verifies claim
  meaning, scientific correctness, quote accuracy, reuse rights, or approval.
  A limited exact projectile-model witness is request-bound and recorded in
  the WTM MTM stage; it does not validate the witness's assumed SI units or
  narration claims. The standalone MTM and PTM engines are not yet integrated.
- Projectile lessons share a tested 60-sample/120-frame, 12-fps timing
  contract between the exact model witness and QCS1 preview orchestration.
  Physical flight time remains distinct from illustrative animation time;
  numeric witness-to-render comparisons remain future work.
- Local, bounded PDF/EPUB/TXT/Markdown extraction, eSpeak narration, and a
  self-contained 10-second AVI preview are available. Corpus-wide semantic
  search, reviewed narration, and a production renderer remain incomplete.
  Current render paths may require external tools or services; an optional
  external TTS preview sends its script text to that service.
- Lesson review packages now include a draft-only, versioned source-page
  evidence receipt. Attached sources resolve file identity and bounded page
  text addresses; this adapter does not establish claim meaning, quote
  accuracy, reuse rights, or human approval.
- Lesson packages now also include a versioned scene handoff binding each
  authored beat's presentation interval, referenced visual definition, source
  IDs, and narration digest. It is planning-only: the current C17/QCS1/Rust
  pipeline does not use authored geometry or render narration from it. An
  optional native-preview adapter maps its beat timing to bounded phase labels.

Treat every generated video as a draft until the required evidence, calculation,
artifact, rights, and human-review gates have passed. GitHub Actions is an
optional build/check runner, not a persistent application backend or a
publishing system.

## Intended workflow

```text
local book or topic request
          |
          v
 RTM: resolve and organize cited knowledge
          |
          v
 FTM / MTM: retain evidence, provenance, and memory
          |
          v
 PTM / Lisp: produce a reviewable lesson and scene plan
          |
          v
 Fortran: calculate bounded numerical witnesses
          |
          v
 VTM / WTM: validate artifacts and lay out presentation time
          |
          v
 C17 QCS1 contract -> Rust scene renderer -> reviewable video package
```

This is the target architecture, not a claim that every engine handoff already
exists. QCOS is intended to keep its source material local, make each
transformation inspectable, and fail visibly when evidence or validation is
missing. The quaternion, octonion, and complex-Hilbert examples in the
unified-matrix artifact are illustrative mathematical channels, not a physical
spacetime model.

## Repository layout

| Directory | Responsibility |
|---|---|
| [`core/`](core/) | C17 scene/IR contracts and the existing C++ core |
| [`graphics/rust/`](graphics/rust/) | Rust scene and animation renderer |
| [`numerics/fortran/`](numerics/fortran/) | Bounded numerical witnesses |
| [`planner/lisp/`](planner/lisp/) | Deterministic symbolic lesson planner |
| [`tools/`](tools/) | Current Python authoring, validation, build, and migration glue |
| Root Python scripts and engine modules | Legacy entry points and modules retained until their import and CLI paths have migration tests |
| [`tests/`](tests/) | Unit, contract, parity, and workflow tests |
| [`book/`](book/) | Existing local book and curriculum material; preserved in place |
| [`QCOS/third_party/`](QCOS/third_party/) | Imported reference source and its license notices |
| [`docs/`](docs/) | Workflow, capability, status, and architecture documentation |

This is a staged source migration: the Lisp, Fortran, and Rust engines have
been moved into responsibility-based folders, while legacy root Python modules,
entry points, and bundle snapshots remain at established paths until their
clients are mapped and tested. Books, third-party trees, fixtures, and
generated outputs are intentionally not relocated.

## Try the current workflow

Run the Python tests and the small native contract checks:

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
make -f Makefile.mk test-c17
make -f Makefile.mk test-mir
make -f Makefile.mk test-animation
```

Create a validated lesson review bundle from the authored example:

```bash
python3 tools/lesson_pipeline.py \
  examples/lesson_requests/projectile-motion.json
```

For one-input routing from a curated topic, use:

```bash
python3 tools/topic_to_video.py "projectile motion"
```

This writes a draft review package under
`outputs/lessons/qcos-projectile-motion-lesson/`, with the exact topic
resolution, lesson request, source and claim receipts, timing matrices, and
projectile witness, and the versioned scene handoff. The handoff is a renderer
input boundary, not a render receipt. It does not render a video by default;
`--render` uses the configured local renderer and remains subject to review
gates.

To prepare the local narrated-render environment once, then generate a draft
video from one topic:

```bash
make -f Makefile.mk setup-video
make -f Makefile.mk topic-video-render VIDEO_TOPIC="projectile motion"
```

The render target uses the same isolated `VIDEO_ENV` as setup. It runs the
local Manim/XTTS renderer and video QA; the lesson script is not sent to a
hosted TTS service. Setup and the first XTTS model run may need network access
to install packages or fetch model weights. On success, the command prints the
video and review paths. The default bundle is
`outputs/lessons/qcos-projectile-motion-lesson/`, containing
`qcos-projectile-motion-lesson.mp4`, `captions.srt`, `review.html`, and
`pipeline.json`.

Only curated RTM topics are accepted; use
`python3 tools/topic_to_video.py --list-topics` to see current coverage.
Unlisted topics fail with available choices instead of generating an
unsupported or ungrounded lesson. The result remains an unreviewed draft; read
the evidence and pending-claim sections in `review.html` before using it.

To pass that handoff to the separate 10-second native physics preview:

```bash
python3 tools/projectile_video.py \
  --lesson-handoff outputs/lessons/qcos-projectile-motion-lesson/lesson_scene_handoff.json \
  --output outputs/projectile-lesson-visual-preview.mp4
```

This compresses lesson timing into 16 visual phase slots, reserving at least
one slot per beat and duration-weighting the remainder. It is a visual overview
with procedural audio, not the narrated 150-second lesson; the actual QCS1
trajectory geometry still comes from the bounded physics-sample path.

Outputs are written under ignored `outputs/` directories. They are review
materials, not a cited, narrated, approved, or publish-ready video. The
multi-language preview can be attempted with:

```bash
make -f Makefile.mk projectile-preview
```

That preview requires the native tools documented in
[`QCOS/README.md`](QCOS/README.md), including the Fortran, Lisp, Rust, and
media toolchains. Missing tools must be reported; they are not silently
substituted. For exact input formats, examples, limits, and current commands,
see [`INPUT.md`](INPUT.md). For engine boundaries and the staged video workflow,
see [`docs/VIDEO_WORKFLOW.md`](docs/VIDEO_WORKFLOW.md) and
[`docs/STATUS.md`](docs/STATUS.md).

The C17 kernel remains the bounded validation and journal boundary. Python
coordinates versioned engine adapters; renderers and media encoders stay
outside the kernel. The authored lecture route and the multi-language physics
preview are not yet one narrated-render pipeline.

## Design rules

1. Keep the source book, page locator, claim, calculation, scene, and output
   connected by explicit provenance.
2. Verify numerical results independently before rendering them.
3. Keep the shared scene contract versioned; do not grow divergent renderers
   inside the planner or numerical engines.
4. Preserve an explicit unreviewed-preview boundary. No automatic publishing.
5. Keep optional network services and cloud execution outside the offline
   knowledge and verification boundary.
6. Move project-owned code only after path, build, and test dependencies are
   mapped. Preserve attribution and licenses for imported material.
