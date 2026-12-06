# QCOS lesson-to-video workflow

This document defines the next production workflow for source-grounded math
and science videos. The goal is polished, intuitive mathematical storytelling
with an original QCOS visual identity. 3Blue1Brown is a quality reference for
clarity, pacing, and visual explanation—not a template to copy shot-for-shot,
including its distinctive animations, branding, or presentation.

The workflow is a target specification, not a claim that the current renderer
already produces finished lessons. Current implementation status and commands
are recorded in [QCOS/README.md](../QCOS/README.md).

## What works today

- The legacy authoring and rendering pipeline is mainly Python and uses
  external rendering/audio packages.
- Bounded ideal-projectile and simple-harmonic-oscillator previews join the C++
  preflight, Common Lisp beat planner, Fortran numerical sidecar, C17 scene
  validator, Rust raw-frame renderer, original procedural sound design/
  soundscape modules, and FFmpeg packaging. They are engineering previews,
  not reviewed or publish-ready lessons.
- The Rust renderer supports a fixed 480x270, 12 fps, 10-second preview. Its
  QCS1 reader draws bounded rectangles, circles, lines, and arrows; connected
  lines can represent a curve or field line, and line/arrow timing controls
  reveal progress. Projectile and harmonic-oscillator sample paths are
  supported.
  The reusable Rust library provides frame timing, easing, and polyline
  sampling, but this is not yet a general animation library.
- The C17 scene contract validates fixed-capacity rectangles, circles, lines,
  and arrows and encodes them as QCS1. It does not yet describe native text or
  equation objects, general keyframes, or full scene layout.
- A separate initial C17 integer Machine IR (`QMIR` v1) provides fixed-capacity
  arithmetic instructions and a deterministic bounded interpreter. The
  physics-preview pipeline still passes scene data through QCS1; frontend
  lowering into QMIR and integration with the command core remain future work.
- The Lisp planner returns deterministic, model-specific motion phases. It
  does not write or verify factual narration. The Fortran sidecar implements
  bounded projectile and simple-harmonic-motion calculations, not a general
  scientific-computing library.
- The preview synthesizes a seeded ambient pad and original whoosh/chime cues
  with the project's Python sound-design modules, then checks the AAC audio
  stream. This is accompaniment, not narration or a complete audio library.
- Compact projectile and harmonic-oscillator animation inputs are available at
  [`examples/animations/projectile.json`](../examples/animations/projectile.json)
  and
  [`examples/animations/harmonic-oscillator.json`](../examples/animations/harmonic-oscillator.json).
  They accept a model-specific title and numeric parameters; the native
  preview consumes Lisp-authored motion phases, Rust keyframe sampling, and
  Fortran-generated bounded samples cross-checked against an independent
  reference. It is an incremental animation slice, not a general-purpose
  authoring format or a replacement for the Python batch pipeline.
- The existing `make -f Makefile.mk projectile-preview` route requires native
  compilers, SBCL, .NET, FFmpeg, and FFprobe. It has not been deployed to
  Google Cloud by this specification.

Do not silently replace, bypass, or weaken these checks while extending the
workflow. Keep the existing production pipeline until an alternative passes
its own behavior, output, and failure-path tests.

## Existing GitHub Actions batch workflow

The existing [render_shorts.yml](../.github/workflows/render_shorts.yml)
remains the batch runner; it is extended rather than replaced. Push and pull
request runs retain the lightweight build, content, and static checks. A
manual dispatch adds a format selector (`short`, `lecture` over 90 seconds, or
`all`) and still defaults to the prior all-rows behavior.

The full audio/video render is opt-in and requires an explicit
`content_rights_confirmed` attestation that every selected script and source is
original or authorized and that the request does not imitate a creator's
distinctive style.
The batch always requires schema, current-core, renderer-route, and novelty
gates; physics-oracle and visual-QA gates are enabled by default and can only
be disabled explicitly for draft diagnostics. It creates review artifacts
only; it has no YouTube publishing credentials or upload step. A lecture
selection with no eligible rows fails instead of returning an empty successful
batch.

### Topic-only RTM route

`knowledge_base/rtm_topics.json` is the initial local RTM topic index. It maps
plain-language aliases to curated, versioned lesson requests; it does not yet
extract or semantically search book contents. Start with one topic:

```bash
python3 tools/topic_to_video.py "Faraday's law of induction"
# or list the topics currently covered
python3 tools/topic_to_video.py --list-topics
```

By default this runs the existing schema, citation, physics-oracle, and route
gates and writes a review bundle. Add `--render` to render through the local
Manim/XTTS path and run video QA. For a one-time environment setup followed by
one-topic rendering, run:

```bash
make -f Makefile.mk setup-video
make -f Makefile.mk topic-video-render VIDEO_TOPIC="projectile motion"
```

`topic-video-render` uses the same isolated `VIDEO_ENV` as setup and prints
the packaged MP4 and review-page paths after a successful render. The local
XTTS inference does not send narration to a hosted TTS service, though package
installation and first-use model weights may require network access. The
`topic-video` Make target accepts `VIDEO_TOPIC` and optional `VIDEO_RENDER=1`
for review-only or render-enabled runs. The dedicated
[`qcos-topic-video.yml`](../.github/workflows/qcos-topic-video.yml) manual
workflow accepts only the topic text and uploads the draft review package; it
does not publish the video or claim rights approval. Topic resolution is exact
against the local aliases. Uncovered topics fail with the current coverage
list rather than triggering invented facts or external retrieval.
The GitHub-hosted job is not air-gapped: it installs packages and may fetch
XTTS model weights, but speech inference runs locally on the runner rather than
sending narration to a hosted TTS service. A disconnected render requires those
packages and model assets to be provisioned locally first.

The curated starter topics include Faraday induction and ideal projectile
motion. Each resolves to an original draft request; the Faraday entry also
includes a bibliographic Feynman reference whose edition-specific locator
still needs review. Add further topics only after their source locators,
assumptions, equations, and original narration are curated into a request and
their visual routes pass the same gates. The exact RTM alias resolution is
included and hash-registered in its review package; this is curated lookup,
not book search. The lesson route records draft-only FTM source identity and
a VTM-compatible pending-only claim receipt, but does not invoke the
standalone engine bundles. Projectile lessons also bind the limited exact
model witness into the WTM's MTM stage; this is not the standalone MTM engine.
PTM remains future work.

Each lesson review package now includes `work_time_matrix.json`. It records a
deterministic, word-weighted segment timeline with millisecond boundaries,
plus the intended engine-stage dependencies. The timeline is a presentation
estimate, not physical time or a measured render duration; CSV beats and
estimated captions use the same boundaries. FTM reports
`integrated_draft_only` when the source receipt is present; VTM reports
`integrated_pending_only` when the structural claim receipt is present, and
all claims remain `PENDING`. MTM reports
`integrated_limited_projectile_model` only when the request-bound exact
projectile witness is present; its unit convention is assumed, and it does
not verify narration claims or renderer output. Otherwise MTM remains
`not_integrated`. Lisp and the authored-lesson C17 scene gate remain
`not_integrated`; RTM exact-alias routing is recorded only when the topic
route was used, and direct requests show `not_recorded`. PTM is currently
`not_requested` because request schema v1 has no program-trace input. The
matrix is planning-only and does not change the existing draft-render policy.

The package also contains `unified_space_time_matrix.json`, a dependency-free
five-axis data view of scene x/y/z, presentation time, and lesson-step order.
It preserves engine order and statuses as separate lanes, with elapsed engine
times null until measured receipts exist. Its worldline is a presentation
path, not a physical trajectory. Physical time is unmodeled; `t -> i*tau` is
symbolic only. Quaternion and octonion values are illustrative algebra
channels, separate from the complex Hilbert-state vector; this is not a
unified physical theory and does not imply the engine adapters ran.

`atsw_matrix.json` adds a planning-only projection over the validated
manifest, work-time matrix, and unified matrix. It maps workflow stages to A,
presentation intervals to T, scene coordinates to S, and the ordered lesson
presentation path to W. It does not model physical action, a field volume,
physical time, observer worldlines, null geometry, or conservation; declared
equations are not evaluated. See the [bundle capability inventory](SAEM_UNIFIED_BUNDLE_CAPABILITIES.md)
for the source snapshot crosswalk and migration boundaries.

The lesson package also emits `lesson_scene_handoff.json`, schema v1. This
adapter binds each WTM interval to its authored beat, referenced visual
definition, source IDs, and a digest of its narration without copying the
narration into the handoff. Its timebase is lesson presentation milliseconds;
physical model time is separate. The opt-in `tools/projectile_video.py
--lesson-handoff` adapter consumes this contract for a bounded visual-only
preview: it maps lesson intervals into 16 phase-label slots across the fixed
10-second animation. The Rust renderer displays those labels;
C17/QCS1 trajectory geometry continues to come from Fortran physics samples.
Narration text/audio and captions are not consumed by this adapter, and the
preview is not a narrated lesson or approval receipt. Every beat receives at
least one slot; remaining slots use largest-remainder duration weighting. See
the [README usage example](../README.md#try-the-current-workflow).

At present, `content_batch.csv` has six short rows. A new 150-second,
independently written projectile-motion example is available as a **draft**
request; it is not Feynman-derived, reviewed, or ready to publish. The local
Feynman book files are not proof of reuse permission, and the pipeline does
not imitate Feynman's distinctive style. Other long lessons require a
reviewed, authorized request or CSV entry.

The QCOS native Actions job installs Rust, .NET, SBCL, gfortran, and FFmpeg;
runs C17, Rust, audio, and batch-selection tests; builds both current
cross-language physics previews; and uploads them as artifacts. Each
ten-second preview is an integration witness, not a long-form lesson.
The separately gated full-render job uses the existing Manim/TTS batch
pipeline.

## Input and project contract

`tools/lesson_request.py` implements the first versioned JSON intake boundary.
Validate the supplied draft and build a review bundle locally with:

```bash
python3 tools/lesson_pipeline.py \
  examples/lesson_requests/projectile-motion.json
```

The output bundle contains a CSV for the existing renderer, a provenance
manifest with request/narration hashes and citations, segment-level estimated
captions, and an evidence-linked HTML review sheet. The compiler checks
request bounds, citations, beat/visual IDs, narration duration, physics-oracle
rules, schema, and renderer routes before writing the CSV.
It also writes `lesson_memory.json`: a hash-linked authoring summary containing
the cited sources, equations, and narration beats. This memory is explicitly
draft-only context; it cannot verify claims, grant rights, or replace source
evidence or human review.
When a request contains a projectile visual, the draft package also includes
`projectile_witness.json`. It checks exact horizontal and vertical
finite-difference identities using rational arithmetic and the visual's
speed, angle, and gravity values. It checks the launch-speed identity
symbolically using `cos(theta)^2 + sin(theta)^2 = 1`; it does not approximate
trigonometric values or compare against renderer output. Initial position and
velocity components remain symbolic. SI units are an assumed model convention,
not encoded or validated input metadata. Source accuracy, narration claims,
and physical assumptions are not verified. It also checks the exact 90-degree
vertical-launch return-to-height boundary case, assuming equal launch/landing
heights, constant gravity, and no air resistance. Claim verdicts remain
`PENDING`.
The shared preview contract maps 60 physics samples inclusive of flight
endpoints onto 120 illustrative animation frames at 12 fps; animation time is
not physical flight time. The review receipt records this schedule, but a
numerical witness-to-rendered-frame comparison is not yet implemented.
`qcos-intuition-v1` is an original profile routed through the current
style-genome system; it is not a copy of another creator's signature style.

### Local book intake and narrated AVI draft

The local book adapter extracts bounded, location-addressable text from PDF,
EPUB, UTF-8 TXT, and Markdown files. PDF citations use page numbers, EPUB
citations use spine chapter titles, and plain-text citations use form-feed
pages or line ranges. It records the source SHA-256 and does not OCR scanned
pages, infer claims, or semantically search the corpus:

```bash
python3 tools/ingest_book.py book.epub --pages 1-3 \
  --output outputs/source-notes
```

An author can create an existing batch-runner pack and optionally render a
short local preview with an original narration script:

```bash
python3 tools/book_to_video.py book.epub \
  --topic "A short topic" --pages 1-3 \
  --script-file narration.txt --render --rights-confirmed
```

The preview uses eSpeak NG/eSpeak locally for speech and the Rust QCS1 renderer
for graphics, then packages raw RGB frames and PCM narration into a
self-contained, uncompressed AVI without FFmpeg. It is fixed at 480x270,
12 fps, and 10 seconds; narration longer than 10 seconds is rejected. The
renderer title is limited to 40 ASCII characters. Install SBCL, Cargo, and
eSpeak NG/eSpeak to use this authoring route. The explicit rights flag is an
attestation, not a rights determination. The generated `lesson.avi` and
`preview_receipt.json` are always marked as an unreviewed draft; the preview
does not validate claim meaning, source rights, calculations, or human
approval. This is a local vertical slice, not the complete production
renderer.

### Three-minute Feynman-physics starter lesson

The original Faraday-induction draft applies the same bounded intake and
verification path:

```bash
python3 tools/lesson_pipeline.py \
  examples/lesson_requests/feynman-faraday-induction.json
```

It creates a review bundle under
`outputs/lessons/feynman-faraday-induction/`. The narration is newly written;
the Feynman Lectures entry is a bibliographic `reference_only` citation, not a
claim of permission to reproduce its text or figures. Its edition-specific
page and rights still require review. The request remains a draft and this
validate-only command does not render or publish a video. Prepare the local
Manim and XTTS environment, then render the draft:

```bash
bash tools/setup_video_env.sh
make -f Makefile.mk video
```

The setup uses Conda for the Python/media stack and requires the system
`dvisvgm` executable for Manim's LaTeX renderer.
The renderer uses local XTTS narration, Manim visuals, FFmpeg packaging, and
the current schema, physics-oracle, route, core, and visual-QA gates. Eligible
drafts use original derivations and bibliography-only `reference_only`
sources, with no attached source files; they render without review or rights
attestation and remain unapproved. Requests containing attached source files
or other rights bases require `--rights-confirmed` (or
`VIDEO_RIGHTS_CONFIRMED=1` through the Make target). `--production` still
requires reviewed content, authorized rights, and reviewer/date metadata.
Successful output is packaged with an MP4 hash, captions, provenance
manifest, and QA/render receipt. A failed gate leaves a failed receipt and
does not create a success-shaped video package. Rendering never publishes to
YouTube.

For an interim output while the QCOS renderer is still being built, install
`Pillow`, `imageio-ffmpeg`, and `gTTS`, then run:

```bash
python3 -m pip install Pillow imageio-ffmpeg gTTS
python3 tools/lesson_pipeline.py \
  examples/lesson_requests/projectile-motion.json \
  --external-preview --rights-confirmed
```

This external path still builds and checks the current core and runs schema,
oracle, and route gates before rendering. It sends narration text to Google
Translate TTS, generates a temporary voice track, draws a 480x854 original
QCOS projectile explainer with Pillow, adds seeded QCOS ambience, encodes an
H.264/AAC MP4 using the FFmpeg binary bundled with `imageio-ffmpeg`, decodes
the finished streams as an output check, and writes segment-aligned captions.
It is a draft preview and cannot be selected as production output. The native
renderer remains the production path.

Current request fields include:

| Field | Requirement |
|---|---|
| `schema_version`, `video_id` | Version 1 and a stable, path-safe lesson ID |
| `title`, `topic`, `question` | Working title, subject, and guiding question |
| `audience`, `language` | Intended learner background and language |
| `target_duration_sec`, `orientation` | Bounded lesson length (over 90, up to 600 seconds) and frame orientation |
| `sources` | Source IDs, locator, rights basis, assumptions, and optional repository-local file path |
| `segments` | Original narration, beat type, visual focus, and one or more valid source IDs per segment |
| `equations`, `visuals` | Display equations and bounded, routed QCOS visual primitives |
| `style_profile` | Currently `qcos-intuition-v1` |
| `review_status`, `rights` | Draft/reviewed state and source-rights status; reviewed requests also identify reviewer and date |

For individual source entries, `rights_basis: "reference_only"` records a
bibliographic citation without asserting permission to reuse that source's
text, figures, or other protected material. The request's own rights basis
remains separate.

The request is an authoring boundary, not a document ingestion service.
Optional local source files are only hashed and recorded; the compiler does
not extract book text, fetch arbitrary URLs, or execute uploaded programs.
The workflow accepts a repository-relative `lesson_request` path and a
`lesson_renderer` choice (`external_preview` or `manim`) and runs the same
orchestration command in its manual render job. Choosing external preview
sends narration to Google Translate TTS. A request still needs the separate
manual `content_rights_confirmed` attestation before rendering.
Unreviewed requests are forced to draft resolution. Rendering produces review
artifacts only and never publishes to YouTube.

## Processing gates

Each gate either emits a validated artifact or a clear failure. A later gate
must not disguise an earlier failure as a complete video.

1. **Intake and limits**
   - Validate the request schema, file types, byte/page limits, output profile,
     destination, and tool availability.
   - Create a unique job directory and record request, toolchain, and policy
     versions. Never let stale files from an earlier render satisfy a gate.
   - Keep source inputs read-only; write generated material only inside the
     job's designated output directory.

2. **Source ingestion**
   - Hash each source before processing. Preserve document identity, page
     numbering, extracted text, and page-level locators.
   - Mark text from OCR as uncertain and require review against the page image.
     Report encrypted, malformed, unsupported, or scanned-only documents
     explicitly.
   - A source excerpt is evidence to inspect, not approved narration.

3. **Claim and evidence ledger**
   - Split teaching statements into reviewable claims. Each claim links to an
     exact source excerpt/page or to a named derivation with inputs,
     assumptions, units, and a reproducible check.
   - Keep unsupported claims in a visible unresolved state; never fill evidence
     gaps with generated prose.
   - Preserve provenance from claim to script line and scene element.

4. **Mathematical and scientific checks**
   - State the model, assumptions, units, valid input ranges, and numerical
     tolerances before calculating.
   - Compute with the selected domain engine and cross-check with an
     independent implementation, exact identity, or known boundary case.
   - Reject non-finite, out-of-range, dimensionally invalid, or disagreeing
     results. Do not silently substitute the Python reference when a required
     Fortran witness is unavailable.
   - Store values and units separately from display-formatted equation text.

5. **Lesson plan and script**
   - Ask the Lisp planner for a bounded structure: motivating question,
     intuition/model, derivation, worked example, visual explanation, recap,
     and checks where appropriate.
   - Draft short narration only from reviewed claims and verified results.
     Associate script sentences with claim IDs, citations, and intended scene
     beats.
   - Human review is required for factual language, pedagogical sequence, and
     pronunciation before recording or synthesis. The planner cannot approve
     its own output.

6. **Storyboard and scene compilation**
   - Compile reviewed beats into a versioned, language-neutral scene IR.
     Include canvas, coordinate systems, semantic object IDs, layers, timing,
     transforms/keyframes, text/equations, color, and references back to claim
     IDs.
   - Validate IDs, bounds, timing, supported primitives, resource limits, and
     references before rendering. Unknown scene versions/features fail closed.
   - Produce a contact sheet or low-cost storyboard preview first. Review
     equation layout, visual hierarchy, contrast, labels, and timing before a
     full render.

7. **Deterministic rendering**
   - Render a fixed frame schedule from the validated scene IR. Given identical
     scene bytes, renderer version, fonts/assets, and output profile, frame
     pixels must be reproducible within a documented platform tolerance.
   - Keep simulation and visual animation timing distinct. A diagram may
     illustrate a physical result without implying the animation's playback
     time is physical time.
   - Make layout, typography, and colors legible at the final output size.
     Maintain a cohesive original visual system: restrained palette, clear
     motion, consistent labels, and purposeful transitions.

8. **Narration, captions, and audio**
   - Attach only a teacher-approved script or explicitly reviewed recording.
     TTS is an optional replaceable production adapter, not a truth source. The
     current procedural pad and sound cues are a sound-design witness, not
     narration or a complete audio production system.
   - Keep the approved script, audio, and caption text aligned. Generate
     time-coded captions and provide an audio-free review route.
   - Check clipping, silence, synchronization, subtitle bounds, and total
     duration. Do not claim this native workflow currently provides narration;
     the physics previews only have procedural accompaniment.

9. **Encode and inspect**
   - Package frames and audio with an explicitly selected OS-provided encoder.
     The encoder packages media; it must not change claims or scene values.
   - Probe the result and verify codec/container, dimensions, frame rate,
     duration, frame count, audio streams, and subtitles against the request.
   - Fail if the encoder exits unsuccessfully, required streams are absent, or
     output metadata is outside the profile.

10. **Human review and release**
    - Review the video alongside the script, claim ledger, storyboard, and
      citations. Check mathematical correctness, pacing, readability,
      accessibility, audio, and visual continuity.
    - Outputs are `DRAFT` or `UNREVIEWED` until an identified reviewer approves
      the exact artifact digest. Approval never transfers to a re-rendered
      artifact.
    - Keep publication/export as a separate explicit action. Never publish
      automatically after a successful render.

## Output package

One job produces a self-contained, inspectable package, for example:

```text
lesson-job/
  request.json
  sources/
    source-index.json
    extracted/
  evidence/
    claims.json
    calculations.json
  lesson/
    plan.json
    script.md
    storyboard/
  scene/
    scene.json
  render/
    lesson.mp4
    captions.vtt
    contact-sheet.png
  review/
    review.json
  manifest.json
```

The package layout is proposed; it is not a description of files emitted by
the current preview. Omit unavailable artifacts rather than creating empty
files that imply success. The manifest should record:

- Overall state (`DRAFT`, `UNREVIEWED`, `REVIEWED`, or `FAILED`) and named
  errors.
- Request, source, script, scene, audio, and final-video SHA-256 digests.
- Source file identities and page citations, plus claim-to-script-to-scene
  mappings.
- Model assumptions, units, numeric checks, and witness versions.
- Scene schema, renderer, fonts/assets, encoder, and toolchain versions.
- Requested and measured output properties.
- Reviewer identity, decision, timestamp, and the exact reviewed digest when
  approval exists.

Do not include credentials, access tokens, private URLs with embedded
credentials, or unneeded personal data in manifests or logs.

## QVOS capability engines in the video pipeline

MTM, VTM, PTM, and FTM are capability engines in the QCOS family, not four
visual backends. Their standalone bundles currently have no shared video
adapter API, so the roles below define the integration boundary; they do not
claim that the bundles are already invoked by the lesson pipeline.

| Engine | Video-pipeline responsibility | Bounded handoff | Current integration status |
|---|---|---|---|
| FTM (File Time Matrix) | Inventory selected local source files and preserve file identity and bounded page locators. | Draft-only source/page identity and text-digest receipt; extraction does not establish claim meaning, quote accuracy, or reuse rights. | QCOS lesson adapter records attached source identity and selected pages; quotation checking and manifest-change journaling remain unintegrated. |
| VTM (Verification Time Matrix) | Keep claim, evidence, and attestation records integrity-checked; leave unsupported or unattested claims `PENDING`. | A claim verdict and journal/receipt reference. VTM checks record structure and configured evidence; it does not understand physics prose or replace a human reviewer. | QCOS emits a structural, pending-only receipt; it does not invoke the domain-specific standalone verdict machine or promote claims. |
| MTM (Memory Time Matrix) | Supply only its implemented bounded exact-arithmetic or mathematical witnesses for a lesson calculation. | Typed inputs, units, result, limits, and check identity. A passing relation is not a proof of every surrounding physical assumption. | A limited Python projectile-model witness is request-bound and reflected in the WTM MTM stage; the standalone MTM bundle is not invoked. |
| PTM (programming/toolchain cell) | Compile and execute bounded PTL/ISA examples when a lesson teaches an algorithm or computation. | Program/source digest, bounded execution result, and trace/receipt. PTM's small VM is not an unrestricted code runner or a general physics solver. | Standalone bundle only; no lesson-pipeline adapter yet. |
| QCOS gates | Validate lesson requests and content routes; preserve explicit job status and receipts. | Versioned request/evidence records and success, blocked, or failed outcomes. | Python/C++ lesson gates are active; the C17 scene/QCS1 validator is used by the native preview, not yet by the Manim lesson route. |

The target lesson path has one visual authority; this is not yet a running
end-to-end adapter chain:

```text
local book copy -> FTM source identity/locator -> VTM claim/evidence state
  -> MTM exact witness + Fortran numerical witness
  -> optional Julia/R/Python independent checks
  -> optional PTM execution trace
  -> Lisp lesson/scene plan -> QCOS C17 scene gate
  -> one Manim renderer -> local FFmpeg package and artifact probe
```

Python coordinates this path; it does not decide whether a claim is true.
Lisp orders only claims and witnesses already present in the plan. Fortran,
Julia, R, and Python may provide independent numerical implementations, but
the exact comparison policy and accepted result belong to the validated
contract, not to whichever runtime produced the value. C and C++ remain core
and engine implementation languages; they do not create a second renderer.
Manim consumes the validated scene plan and owns visual composition. Do not
have MTM, VTM, PTM, FTM, Lisp, Fortran, Julia, or R emit their own competing
pixel output.

For offline use, source files, fonts, Manim dependencies, local speech assets,
and FFmpeg/FFprobe must already be available on the machine. The render job
must not fetch a book, send text to a hosted speech service, download a model,
or silently switch renderers. A missing local asset or engine adapter is a
named blocker, not a reason to skip a verification stage. Each adapter must
exchange versioned serialized records and publish its own digest and status
before the manifest can describe it as used.

The current Faraday-induction request is a reasonable first vertical slice:
its Feynman reference remains bibliographic and page verification is still
open, while the lesson's own derivation and narration remain original. Until
the edition-specific locator is confirmed and the claim/evidence checks are
connected, keep that reference and the resulting video in draft review; do
not imply that the Feynman book, VTM, or FTM approved the lesson.

For a PTM-centered lesson candidate, the local
[`feynman-quantum-1981.pdf`](../book/feynman-quantum-1981.pdf) was readable
through PDF pages 1–3 (journal pages 467–469). Those pages introduce the
difference between approximate numerical calculation and an exact physical
simulation, and motivate locality and finite computational work. Use this as
an original explanation of the idea, not as permission to reproduce Feynman's
prose or figures. The separate 21-page
[`FEYrmp48.pdf`](../book/FEYrmp48.pdf) is image-only in the available local
extractor; it has not supplied verified page-level claims for the Faraday
draft.

## Build an original multi-language animation library

QCOS can build its own animation library. The reliable route is one shared
scene contract and one primary renderer, with language-specific authoring
interfaces—not separate renderers that gradually disagree about timing,
geometry, typography, or animation semantics.

| Component | Initial responsibility | Language boundary |
|---|---|---|
| C17 scene contract | Bounded validation, IDs, timing, stable wire format | Stable C API and versioned serialized scene records |
| Manim lesson renderer | Scene graph, layout, transforms/keyframes, typography, and lesson visuals | Current requested lesson backend; consumes the validated scene plan and does not decide physics |
| Rust native preview renderer | Deterministic vector/frame rendering from QCS1 | Existing bounded physics-preview backend; it is not yet a general lesson backend or a Manim scene adapter |
| Lisp authoring layer | Symbolic lesson beats and a concise scene DSL | Emit validated scene IR; no duplicate pixel renderer |
| Fortran math library | Domain calculations and numerical witnesses with explicit units/ranges | C-interoperable routines or versioned result records; never owns visual truth |
| Julia and R adapters | Optional independent numerical checks for selected lessons | Versioned result records only; no renderer or truth authority |
| Python/CLI | Orchestration, Manim scene adapter, file adapters, testing and migration | Keep claim policy and renderer output behind validated contracts |

### Milestones and acceptance gates

1. **Preserve the current witness.** Keep QCS1 v1 decoding and both physics
   previews working while new capabilities are additive.
2. **Specify a richer scene version.** Add normalized coordinates, paths,
   lines, text/equation asset references, layers, and keyframed transforms.
   Define time units, interpolation, clipping, alpha/color behavior, ordering,
   and version refusal before implementation. Do not reinterpret existing
   QCS1 fields.
3. **Create the Rust library.** Separate scene validation, layout, animation
   sampling, vector output, raster frames, and command-line packaging. Start
   with standard-library-only primitives and deterministic fixtures.
4. **Add language bindings.** Let Lisp author scenes and Fortran provide
   numeric values through the shared contract. Prefer generated or
   hand-checked FFI declarations and serialized golden tests over copied
   renderer logic.
5. **Prove visual behavior.** Golden-test canonical scenes at selected frames;
   check bounds, text overflow, timing boundaries, ordering, and exact
   deterministic re-renders. Compare independent language outputs at the
   serialized contract boundary.
6. **Add teaching-quality features incrementally.** Typography and equation
   layout, camera/viewport transforms, graphs, vector fields, diagrams,
   transitions, voice/caption synchronization, and reusable lesson templates
   each need focused visual fixtures and accessibility checks.
7. **Make video packaging replaceable.** Keep frame production independent
   from FFmpeg or a cloud service. Probe every final artifact and retain the
   frame/scene manifest for diagnosis.

The first useful library is not a feature-for-feature Manim clone. It is a
small, dependable scene API that can produce attractive diagrams and
animations from verified lesson content. Expand only when real lessons and
tests demonstrate the need.

## Google Cloud execution

The deterministic workflow can run in a Linux container on Google Cloud; this
document does not deploy it or imply an existing Google Cloud integration.

**Recommended first target: Cloud Run Jobs for a single CPU render.** Build a
versioned container containing the required compilers, SBCL, .NET runtime,
FFmpeg/FFprobe, and QCOS sources. A job reads a validated request and selected
source objects, writes the package to a private Cloud Storage location, then
exits. Cloud Run Jobs are batch tasks rather than request-serving services and
support configurable task timeouts and retries. Make job stages idempotent and
key outputs by request and toolchain digests so retries cannot mistake stale
artifacts for a fresh render.

**Use Google Cloud Batch when workload shape justifies it.** Batch is better
suited to queued workloads, many independent renders, parallel frame/variant
tasks, or explicitly selected VM/GPU resources. Start with one task per lesson;
parallelize only after the renderer can prove deterministic segment boundaries
and safely join outputs.

Cloud deployment requirements:

- Pin container images and tools; record image digest and region in the
  manifest. Keep deployment configuration separate from lesson facts.
- Use a dedicated least-privilege service identity and private buckets.
  Separate read access to selected inputs from write access to one output
  prefix. Do not place service-account keys in source, images, requests, or
  logs.
- Apply explicit object size/page/time limits, per-job CPU/memory/disk limits,
  request deadlines, retry limits, and storage lifecycle/retention rules.
- Use private object references, not public buckets. Do not log extracted
  source text or narration unnecessarily. Confirm data retention and regional
  requirements before uploading books or student information.
- Treat cloud success as compute completion only. The same deterministic
  validation, artifact probing, teacher review, and explicit release gates
  still apply.
- Track Cloud Run/Batch compute, storage, network egress, and logging costs.
  Keep local execution working so the cloud is an optional runner, not a
  required authority or runtime dependency.

Official service references:

- [Cloud Run Jobs](https://cloud.google.com/run/docs/create-jobs)
- [Batch for Google Cloud](https://cloud.google.com/batch/docs/get-started)

## First practical end-to-end target

The next production milestone should accept one local lesson request and a
small, permitted source PDF; produce a source index, reviewed claim ledger,
bounded math witness, teacher-editable script, validated storyboard, render
with original sound effects, and a provenance manifest; then stop for human
review. Do not emit empty caption files or claim narration before those
features exist. Add narration and cloud execution after the local artifacts
and review gates are reliable. The existing physics previews remain separate
engineering tests until they gain source citations, script review, general
scene support, and complete output QA.
