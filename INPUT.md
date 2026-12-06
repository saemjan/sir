# QCOS video inputs: authoring guide

This guide explains the input files that QCOS can use today, how to validate
them, how to render the existing native physics previews, and how the input
architecture is intended to grow. It distinguishes working features from
planned features: a valid input is not by itself a reviewed lesson or a
publish-ready video.

## Choose the input workflow

| What you want to do | Input | What it produces today |
|---|---|---|
| Render ideal projectile motion | `examples/animations/projectile.json` | A fixed 10-second, 480x270, 12 fps MP4 preview, with procedural sound and an unreviewed manifest |
| Render simple harmonic motion | `examples/animations/harmonic-oscillator.json` | The same bounded native preview profile, with oscillator samples and motion phases |
| Prepare a cited, narrated lesson request | `examples/lesson_requests/projectile-motion.json` | A validated CSV, provenance manifest, estimated captions, and HTML review sheet |
| Render a full batch from CSV | `content_batch.csv` | Legacy Python/Manim/TTS batch output, subject to its gates and dependencies |

These are separate routes. The compact physics JSON currently describes only
the two listed models; it does **not** describe arbitrary scenes, narration,
citations, or a full lesson. A lesson request currently does **not** drive the
Rust raw-frame renderer.

## Fastest working path

To make a projectile preview, copy
[`examples/animations/projectile.json`](examples/animations/projectile.json),
change its fields, and run:

```bash
make -f Makefile.mk projectile-preview \
  ANIMATION_INPUT=examples/animations/projectile.json
```

The renderer writes `build/video/projectile-preview.mp4` and
`build/video/projectile-preview.manifest.json`. Both are generated, unreviewed
artifacts. For simple harmonic motion, use
[`examples/animations/harmonic-oscillator.json`](examples/animations/harmonic-oscillator.json):

```bash
make -f Makefile.mk projectile-preview \
  ANIMATION_INPUT=examples/animations/harmonic-oscillator.json \
  ANIMATION_OUTPUT=build/video/harmonic-oscillator-preview.mp4
```

The second input selects a Fortran-computed sinusoidal displacement with
amplitude and frequency. Use distinct `ANIMATION_OUTPUT` paths to keep both
renders. To prepare a cited lesson instead, copy
[`examples/lesson_requests/projectile-motion.json`](examples/lesson_requests/projectile-motion.json),
edit its content while preserving the schema and linked IDs, then run:

```bash
python3 tools/lesson_pipeline.py \
  examples/lesson_requests/projectile-motion.json
```

That command validates and prepares review files; it does not render the
lesson. Choose the workflow based on the output you need, not just the input
file format.

## 1. Native physics-preview input

The preview accepts a deliberately small, model-specific JSON object. For
projectile motion, start by copying
[`examples/animations/projectile.json`](examples/animations/projectile.json):

```json
{
  "model": "projectile",
  "title": "Projectile Motion",
  "speed_m_s": 20,
  "angle_degrees": 45,
  "gravity_m_s2": 9.81
}
```

### Fields and bounds

| Field | Type | Meaning and accepted values |
|---|---|---|
| `model` | string | Optional; defaults to `projectile`. Supported values: `projectile` and `harmonic_oscillator`. |
| `title` | string | Optional; defaults to `IDEAL PROJECTILE`. If supplied, use 1–40 ASCII letters, digits, spaces, or `=-/.:()`. |
| `speed_m_s` | number | Projectile only: initial speed in metres per second; greater than 0 and at most 1000. |
| `angle_degrees` | number | Projectile only: launch angle in degrees; greater than 0 and less than 90. |
| `gravity_m_s2` | number | Projectile only: gravitational acceleration in metres per second squared; from 0.1 through 100. |
| `amplitude_m` | number | Oscillator only: displacement amplitude in metres; greater than 0 and at most 100. |
| `frequency_hz` | number | Oscillator only: cycles per second; from 0.1 through 1.0. |

The file may omit fields: for projectile motion, the title defaults to
`IDEAL PROJECTILE`, speed to 20 m/s, angle to 45 degrees, and gravity to
9.81 m/s². Unknown fields,
duplicate JSON keys, non-finite numbers such as `NaN`, invalid types, and
fields for the other model are rejected. Keep the file below 16 KiB. For an
oscillator input, the title defaults to `IDEAL OSCILLATOR`, amplitude to 1 m,
and frequency to 0.5 Hz. Although the validator allows a 40-character title,
use a short title (about 30
characters or fewer) to leave room in the fixed-size frame header.

Edit the example and render with:

```bash
make -f Makefile.mk projectile-preview \
  ANIMATION_INPUT=examples/animations/projectile.json
```

Alternatively, pass values directly; explicit command-line values override
matching values in the JSON file:

```bash
python3 tools/projectile_video.py \
  --input examples/animations/projectile.json \
  --speed 25 --angle 35 --gravity 9.81 \
  --output build/video/projectile-25mps.mp4
```

For the oscillator, the corresponding command-line overrides are
`--amplitude 2 --frequency 0.25`; projectile-only flags cannot be combined
with the oscillator model.

The default output is `build/video/projectile-preview.mp4`; a JSON manifest
with the same base name is written next to it. Outputs belong in ignored
`build/` directories, not in source control.

### What the preview computes and renders

For `model: "projectile"`, the preview uses an ideal, level-ground model with
no air resistance:

```text
x(t) = v0 cos(theta) t
y(t) = v0 sin(theta) t - 1/2 g t^2
flight time = 2 v0 sin(theta) / g
```

For `model: "harmonic_oscillator"`, it uses ideal undamped simple harmonic
motion:

```text
x(t) = A cos(2 pi f t)
period = 1 / f
```

It generates 60 bounded Fortran samples, independently checks them against a
Python reference; the projectile also checks its Fortran-computed apex
position and velocity against an analytic witness. The C17 scene contract
validates and encodes bounded samples as QCS1. Rust renders 120 raw frames at
12 fps, draws the sampled path, and moves a marker along it using keyframes.
Lisp supplies model-specific phases: launch/horizontal motion/rising arc/apex/
falling arc/landing for projectile motion, or equilibrium/displacement/
restoring force/turning point/return/cycle complete for the oscillator. FFmpeg
packages the frames and a locally generated procedural soundtrack; FFprobe
checks the finished media streams. The output remains a preview, not a lesson
renderer.

The ten-second display timing is illustrative. For projectile motion it is
not the physical flight time; for the oscillator it is the sample window and
contains the cycles implied by `frequency_hz`. The output is marked
`UNREVIEWED PREVIEW`: it has no narration, source citations, or teacher
approval. Do not present it as a complete lesson.

### Local prerequisites and checks

The preview expects local C and C++ compilers, .NET 8, SBCL, gfortran, Cargo,
FFmpeg, FFprobe, and a Linux GCC/Clang-style shared-library compiler for the
C17 validator. It does not need a cloud renderer or Python media packages, but
Python currently orchestrates the local build, validation, and packaging.
Missing required tools cause an explicit failure.

Run the relevant checks:

```bash
make -f Makefile.mk test-c17 test-media test-animation
python3 -m unittest discover -s tests -p 'test_projectile_video.py'
```

For code/input changes, also render the preview and inspect both its video and
manifest. A passing test suite is not a substitute for checking readability,
framing, timing, and model assumptions in the actual output.

## 2. Cited lesson-request input

For a longer lesson with sources, equations, narration segments, and visual
references, use the versioned schema demonstrated by
[`examples/lesson_requests/projectile-motion.json`](examples/lesson_requests/projectile-motion.json).
This input is for the lesson pipeline, not the compact projectile-preview
command.

Validate a draft request and produce a review bundle:

```bash
python3 tools/lesson_pipeline.py \
  examples/lesson_requests/projectile-motion.json
```

By default, this writes to
`outputs/lessons/<video_id>/`: `lesson.csv`,
`lesson.manifest.json`, `captions.srt`, `review.html`,
`lesson_memory.json`, `work_time_matrix.json`,
`unified_space_time_matrix.json`, `atsw_matrix.json`, and `pipeline.json`.
This is validation and review preparation; it does not render a video.
Topic-only RTM runs also write `topic_resolution.json` and hash-link that
exact-alias resolution in the pipeline receipt.

The unified matrix is a dependency-free planning artifact with five axes:
scene x/y/z, presentation time in milliseconds, and lesson-step order. It
records engine-stage order separately from elapsed time; unavailable engine
durations remain null. Its worldline is a presentation path, not a physical
trajectory. Physical time is unmodeled, and `t -> i*tau` is symbolic only.
Quaternion and octonion examples are illustrative real-coordinate algebra
channels; complex Hilbert vectors remain a separate complex representation.
None of these examples asserts a new physical theory or that the engine
adapters ran.

The ATSW artifact is a planning-only projection: workflow stages map to A,
presentation intervals to T, scene coordinates to S, and the ordered lesson
path to W. It does not model physical action, physical time, a field volume,
an observer worldline, or conservation. Declared equations remain unverified;
V and physical witnesses are explicitly unmodeled.

### Request structure

The root JSON object uses `schema_version: 1`. Its current fields are:

The request file is limited to 1 MB. Unknown fields are rejected, so keep
authoring notes outside the request rather than adding undocumented keys.
The following table describes the supported shape, not a guarantee that every
valid request can be rendered by every backend.

| Field | Requirement |
|---|---|
| `schema_version` | Integer `1`. |
| `video_id` | Unique stable identifier containing lowercase letters, digits, `_`, or `-`; at most 64 characters. It is also used in the default output directory. |
| `title` | Non-empty working title; at most 100 characters. |
| `topic` | Non-empty subject description; at most 240 characters. |
| `audience` | Intended learner background; at most 120 characters. |
| `language` | Language tag/string; at most 32 characters. |
| `orientation` | `vertical` or `horizontal`; defaults to `vertical`. |
| `target_duration_sec` | Number greater than 90 and at most 600 seconds. |
| `review_status` | `draft` or `reviewed`. A reviewed request must include `reviewer`, `reviewed_at`, and authorized rights. |
| `style_profile` | Currently `qcos-intuition-v1`. It does not permit copying a creator's distinctive style. |
| `tagline`, `question` | Non-empty framing text; at most 200 and 500 characters respectively. |
| `rights` | Object with `basis` (`original_derivation`, `public_domain`, `licensed`, or `user_permission`) and `status` (`review_pending` or `authorized`). |
| `sources` | 1–32 source records. Each has a unique path-safe `id`, `kind` (`book`, `web`, `dataset`, or `original_derivation`), `title`, `locator`, and `rights_basis`; optional `assumptions` and repository-local `path` are supported. |
| `equations` | Optional list of non-empty display strings; at most six equations, 120 characters per equation, and 720 combined characters. |
| `visuals` | 1–32 records with unique path-safe `id` and a recognized `type`. Additional fields depend on the selected visual and its route. |
| `segments` | 3–16 narration segments, each with a unique `id`, `beat_type`, `focus`, `narration`, and one or more valid `source_ids`. The focus must name a visual; each citation must name a source. |

IDs use lowercase letters, digits, `_`, or `-`, and must start with a
lowercase letter or digit. The accepted beat types are `hook`, `promise`,
`law`, `experiment`, `emphasis`, `midpoint`, `punchline`, `cta`, and `quiz`.
Narration in each segment is limited to 5000 characters. The combined script
must fit the configured spoken-word rate for the requested duration (1.87–3
words per second).

Optional source `path` values must identify files inside the repository and
be no larger than 25 MB. The compiler hashes a supplied file and records its
identity; it does **not** extract its text, fetch web pages, or prove that
reuse is permitted. Preserve useful source/page locators and assumptions, and
ensure you have permission to use source material and narration.

The complete example is preferable to a hand-built request. Keep every
segment's `focus` linked to a visual ID and every segment's `source_ids`
linked to declared sources. Visual primitive names accepted by the general
schema are not a promise that every renderer implements them; required route
validation must pass before attempting a render.

### A safe editing pattern

When adapting the complete example, change one conceptual piece at a time:

1. Give the lesson, sources, visuals, and segments stable IDs. If an ID
   changes, update every reference to it.
2. Keep at least one visual in `visuals`; set every segment's `focus` to one
   of those visual IDs.
3. Keep at least one source in `sources`; cite its ID from each segment that
   makes a factual or mathematical claim.
4. State assumptions in the source/model description and include the limits
   in the narration. The current schema records assumptions but does not
   prove them or compare narration to the evidence.
5. Re-run validation after each substantive edit. Do not mark the request
   `reviewed` until a person has reviewed the exact script, evidence, and
   rights status.

The word-count rule is a rough duration check, not speech timing. For example,
a 150-second request needs 281–450 recognized spoken words across all its
segments. Pauses, equations read aloud, speaking rate, and pronunciation can
make the actual recording longer or shorter.

### Review and render options

The current external preview path is **not offline**: it sends narration text
to Google Translate TTS, draws only supported projectile visuals with Pillow,
and is preview-only. If you choose it, understand that narration leaves the
machine. Its render dependencies are installed separately:

```bash
python3 -m pip install Pillow imageio-ffmpeg gTTS
python3 tools/lesson_pipeline.py \
  examples/lesson_requests/projectile-motion.json \
  --external-preview --rights-confirmed
```

The legacy Manim route uses `--render --rights-confirmed` and its configured
audio/render dependencies. Neither command makes an unreviewed request
production-ready. Production requires a reviewed request, authorized rights,
reviewer/date metadata, and the explicit production/render/rights flags:

```bash
python3 tools/lesson_pipeline.py \
  examples/lesson_requests/projectile-motion.json \
  --render --production --rights-confirmed
```

Only use that production command after the request and rights have genuinely
been reviewed and the complete dependency set is installed. Render outputs
are review artifacts; there is no automatic publishing step. The current
lesson-request render paths still use the legacy renderer, not the native
Rust projectile preview.

### Common failures

| Message or symptom | What to check |
|---|---|
| `unknown field` / unsupported field | Compare the JSON keys with the versioned schema above. Put comments and notes outside the JSON; JSON comments are not supported. |
| `source_ids` or `focus` validation failure | Confirm each source ID exists in `sources` and each focus matches an ID in `visuals`. IDs are case-sensitive. |
| Spoken words outside the duration band | Adjust the requested duration or narration length. This check is approximate; do not pad a script with empty or repeated text. |
| Unknown primitive or renderer route failure | The schema's primitive catalog is broader than each renderer. Use an implemented route or treat the request as validation-only until support exists. |
| Reviewed request is rejected | Set `review_status` to `reviewed` only after review; include reviewer/date metadata and `rights.status: "authorized"` only when those statements are true. |
| Native preview reports a missing tool | Install the named local compiler/runtime/encoder and rerun. The preview does not silently switch to another renderer. |
| External preview is blocked or unexpected | Check Pillow, `imageio-ffmpeg`, and `gTTS`; remember that the script is sent to Google Translate TTS. This route is not offline or production-capable. |
| Media file exists but is marked unreviewed | That is expected for either native physics preview. Review is a separate human step; a successful encode is not approval. |

## How to write inputs that make better physics videos

Input quality governs the ceiling of the output. Before drafting:

1. **Ask one teachable question.** A title attracts attention; the `question`
   should state what the learner will understand by the end.
2. **State the model and its limits.** Name assumptions such as ideal
   conditions, coordinate conventions, neglected forces, initial conditions,
   and valid parameter ranges. Do not let a simplified model sound universal.
3. **Use traceable evidence.** Give each source a stable ID and a meaningful
   locator (page, section, dataset identifier, or named derivation). Cite the
   relevant source in every segment. A source label alone is not evidence that
   a claim is correct or rights-cleared.
4. **Separate calculation from display.** Put units and values in the
   appropriate visual/model fields; use `equations` for display text. Check
   dimensions and independently verify numeric values before authoring a
   scene.
5. **Make narration speakable.** Use original concise prose, define symbols,
   avoid unsupported claims, and explain what changes in each beat. The
   schema's duration check estimates speech length; it does not judge teaching
   quality, pronunciation, or factual truth.
6. **Storyboard with intent.** Each segment should have a visual focus that
   supports that segment's claim. Keep one main idea on screen, avoid
   overcrowding equations, and make labels readable at the selected
   orientation.
7. **Review the artifact, not just the input.** Inspect the generated review
   sheet, captions, media streams, and numerical witnesses. A green validator
   only means the implemented checks passed.

## Current language and media boundaries

| Layer | Current role in this work | Boundary |
|---|---|---|
| C17 | Fixed-capacity scene validation and QCS1 serialization; a small media demo also writes uncompressed AVI. | Bounded scene contract, not general lesson logic or a complete video container stack. |
| Rust | Reads the bounded QCS1 preview, draws rectangles/circles/lines/arrows and renders raw frames; reusable timing/easing/path/keyframe sampling exists. | Current renderer is a fixed 480x270, 12 fps, 10-second preview, not general text/equation layout or an arbitrary lesson renderer. |
| Fortran | Computes bounded projectile and oscillator samples and the projectile apex state through C-compatible routines. | Numerical witness only; not a general physics engine or scene-authoring language. |
| Common Lisp | Supplies deterministic symbolic lesson beats, including the preview's motion phases. | Does not write factual narration, validate citations, or render pixels. |
| Python | Runs the preview/build integrations, test harnesses, audio sound-design modules, and legacy batch factory. | Python remains orchestration in the native preview and a major component of the existing production path; migration is incremental. |
| FFmpeg/FFprobe | Locally packages the preview and checks output streams. | Packaging and inspection only; do not treat encoding as evidence that the lesson is accurate or reviewed. |

The C17 backend's bounded-memory and deterministic rules apply at its contract
boundary. Frontend runtimes must not pass heap-owned objects into the core;
they should provide validated fixed-size records or versioned serialized data.
The current source tree is still migrating toward that architecture, so do not
mistake the target design for a completed implementation.

## Planned input and capability expansions

The following are goals, not features that today's JSON files can already
express:

1. **Versioned general animation input.** Evolve from projectile-specific
   values to a bounded, documented scene schema with canvas/profile, IDs,
   normalized geometry, supported primitive records, animation intervals,
   interpolation, colors, layer order, and explicit limits. Reject unknown
   versions and unsupported features instead of silently ignoring them.
2. **Richer native Rust renderer.** Grow the renderer from QCS1 primitives
   toward paths, transforms, layers, coordinate systems, keyframed motion,
   vector/SVG previews, and eventually deterministic raster frames for
   authored scenes. Add text, fonts, equation layout, graphs, diagrams, and
   transitions only with explicit dependency choices and visual tests.
3. **Lisp-authored storyboards.** Expand the symbolic planner from fixed beat
   lists to a bounded, reviewable lesson/scene plan that can reference
   approved claims and scene IDs. Lisp may organize evidence-backed material;
   it must not invent facts or silently approve narration.
4. **Fortran domain witnesses.** Add selected numerical models only when each
   has units, input bounds, finite-output checks, tolerances, and independent
   analytic or separately implemented test cases. Keep numerical results
   separate from renderer policy.
5. **Shared contract and bindings.** Define one versioned language-neutral
   scene IR and test C17, Rust, Lisp adapters, and Fortran result exchange
   against the same examples. Keep ownership explicit at every FFI boundary.
6. **Source-grounded lesson input.** Extend the request/review workflow with
   source indexing, page-level evidence, claim IDs, claim-to-script-to-scene
   links, and human-approved narration. A local PDF parser or speech engine
   is not currently provided by the native preview.
7. **Audio and packaging choices.** Add replaceable local narration/audio
   only after rights, timing, pronunciation, and quality checks are defined.
   Keep frame generation independent from the OS-provided encoder, probe
   every final output, and retain deterministic manifests.
8. **Python retirement by parity, not by preference.** Replace orchestration
   and batch components one responsibility at a time only after native
   equivalents pass behavior, artifact, determinism, and failure-path tests.
   Do not remove the legacy route or its dependencies before that evidence
   exists.

Each expansion should include input bounds, versioning, failure behavior,
golden frames or serialized fixtures, cross-language numeric checks where
relevant, output probes, and a human-review boundary. Cloud execution, if
added, will remain an optional compute location: it cannot bypass local
validation rules, evidence checks, rights review, or artifact approval.

For the current implementation status and workflow details, see
[`QCOS/README.md`](QCOS/README.md) and
[`docs/VIDEO_WORKFLOW.md`](docs/VIDEO_WORKFLOW.md).
