# QCOS vision and engineering contract

## Mission

Build an offline-first, source-grounded video authoring system that helps a
teacher explain physics and mathematics visually. A small input should create
a structured lesson draft, not an unchecked claim or an automatic upload.
The teacher reviews the narration and evidence; QCOS makes the calculations,
citations, scenes, and production steps inspectable.

## Product principles

1. **Truth before presentation.** A visual may simplify a model, but it must
   state the model's assumptions and preserve the underlying equation.
2. **Evidence follows the claim.** Every source-based claim carries a document
   digest and page reference. A derivation carries its check or witness.
3. **Determinism in the core.** Given the same validated inputs and version,
   QCOS produces the same core decision, scene description, and receipt.
4. **Bounded execution.** Inputs, scene counts, coordinates, frames, and
   resources have explicit limits. Exhaustion is a visible refusal.
5. **Humans control factual publication.** No generated lesson is represented
   as fact-checked or published without review.
6. **Components have one job.** Policy and exact checks belong to C; scene
   representation and animation to Rust; symbolic sequencing to Lisp;
   numerical kernels to Fortran.
7. **No silent dependency.** A runtime component is either implemented in this
   project or explicitly named as an external platform/toolchain requirement.

## Intended system

```text
PDF / notes / topic
       |
       v
source index + page-level evidence
       |
       v
C17 core: limits, validation, exact checks, citations, receipts
       |
       +---- Lisp: bounded symbolic lesson and scene plan
       +---- Fortran: checked numerical routines
       |
       v
Rust graphics: deterministic scene layout, animation, frames
       |
       v
teacher review -> audio/video package -> QA -> publish-ready artifact
```

The C API is the stable authority boundary. Lisp, Fortran, Rust, and temporary
migration tools exchange versioned, bounded data; none can bypass C validation.
The renderer represents approved meaning but cannot change it.

## Language contracts

| Language | Owns | Must not own |
|---|---|---|
| C17 | Core policy, bounded data, validation, math contracts, provenance | UI, network access, model calls, rendering, unbounded allocation |
| Rust | Scene graph, animation, layout, deterministic frame output | Factual approval or QCOS policy decisions |
| Lisp | Explicit lesson structure and symbolic transformations | Unreviewed factual narration or hidden external calls |
| Fortran | Domain math and numerical methods | Policy, I/O side effects, unverified approximate answers |
| Python | Transitional glue while replacements are proven | Long-term product logic or core truth |

The core and renderer remove third-party application runtime dependencies.
The selected packaging boundary permits an operating-system-provided encoder
only for final media encoding/muxing; it cannot participate in factual
validation or scene generation. The build still requires language toolchains,
and fonts, PDF compression, and audio remain separate engineering problems.
These are not reasons to claim the current product is dependency-free.

## Imported Open Math Harness

QCOS audited the extracted Open Math Harness tree and its archive. Its
capability model, lifecycle controls, service boundaries, approvals, memory,
proof workflow, and adapters are inventoried in
[QCOS/CAPABILITIES.md](QCOS/CAPABILITIES.md). Adopt suitable invariants, not
its Rust runtime or external provider dependencies. Keep its source and
notices separate from original QCOS code.

## Current reality

- Current command core: C++ JSON-lines CLI.
- First additive C17 slice: bounded scene records and integer keyframe sampling;
  it emits a versioned `QCS1` wire record but is not yet wired into the
  production core or a Rust renderer.
- Current video authoring/render path: predominantly Python with third-party
  Manim, media, PDF, and speech dependencies.
- Existing Lisp, Rust, and Fortran code: small sidecars, not the target system.
- No native C-only core, complete native animation library, native PDF reader,
  speech engine, or self-contained MP4 encoder is proven yet.
- The currently available lesson-pack flow requires evidence review and
  narration editing; it does not automatically make a finished video.

The migration must keep this section current. A design is not an implemented
capability; source code is not a verified capability; a successful unit test
is not an end-to-end video.

## Milestones

### A. Inventory and preservation

- Establish exact current build/test baselines.
- Map source files, generated files, books, archives, licenses, and imports.
- Identify duplicates and references before proposing moves or deletions.
- Preserve the imported bundle separately from product code.

### B. C17 contract

- Define fixed-size source, claim, calculation, lesson, and scene records.
- Specify versioning, bounds, integer/rational formats, failure codes, and
  receipts.
- Add C tests for malformed inputs, overflow, capacity exhaustion, deterministic
  output, and citation preservation.

### C. Native graphics

- Implement a standard-library-only Rust crate for an initial 2-D scene set.
- Define coordinates, color, transforms, frame rate, duration, keyframes, and
  easing without implicit defaults.
- Produce inspectable vector output and deterministic frame samples.
- Extend to the final delivery format only after encoding and font strategy is
  agreed and tested.

### D. Lesson and mathematics modules

- Implement Lisp lesson plans as finite symbolic sequences with explicit
  preconditions and review flags.
- Add Fortran numerical routines only with defined units, limits, and
  independent witnesses.
- Verify that both conform to the C scene/lesson contract.

### E. Native source/media path

- Replace PDF parsing with a bounded parser that preserves page citations and
  fails clearly on unsupported compression or scanned pages.
- Decide whether narration is human-recorded, locally synthesized, or both.
- Implement or select a legal, maintainable audio/video encoding approach.
- Keep any permitted OS encoder at final packaging only; never let it alter
  validated scene data or provenance.
- Prove one full source-to-video run and inspect the resulting file.

### F. Consolidation

- Move project-owned code into a small, clear directory structure only after
  tests and entrypoints use the destination paths.
- Delete a file only after no-reference checks, replacement tests, and
  preservation of any unique evidence.
- Remove the legacy Python/Manim path only after the replacement produces
  equivalent or better accepted output.

## Definition of done for a YouTube video

One command should be able to create a draft package from a selected source
and topic, but a release is done only when:

- every factual segment has a citation or a verified derivation;
- all calculations and lesson-plan invariants pass;
- narration is reviewed and matches its visual timing;
- the media file has the requested dimensions, frame rate, duration, and
  audio/video streams;
- visual/audio checks pass and a human inspects the final result;
- the output includes a reproducibility receipt and no private source or
  credential is accidentally included.
