# Open Math Harness capability inventory for QCOS

## Scope and evidence

The project owner identifies the Open Math Harness archive in QCOS as their
own work and authorizes using it as a primary source for this rebuild. The
goal is to translate its useful capabilities into QCOS-native C, Rust, Lisp,
and Fortran implementations—not to make the video product depend on a
separately built harness runtime. Keep any license/notice files included in
the owner's bundle alongside the material they describe.

The QCOS area contains the Open Math Harness ZIP and an extracted
`QCOS/third_party/open-math-harness-main/` tree. The ZIP has 386 files; the
expanded tree has the same 386 paths. One expanded publish-rule file contains
redacted credential-shaped test-fixture strings, so the two copies are not
byte-identical. Retain the supplied archive and extracted tree as the source
reference until a QCOS-native replacement has been implemented and witnessed.

The imported project is a 51-member Rust workspace with roughly 112,500 Rust
source lines. Its own README calls it an application-level capability
microkernel and warns that the full runtime relies on the Open Math OS
deployment environment. This is an architectural inventory, not a claim that
all of its services are independently runnable or suitable for QCOS.

## Capability inventory

| Area | Capability represented in the source | QCOS use |
|---|---|---|
| Kernel | Process identity/state, capability checks and attenuation, revocation, handles, endpoint identity/generation, resource accounting, bounded IPC, cancellation, lifecycle events | Adopt deny-by-default authority, bounded queues, stale-handle refusal, cancellation and explicit lifecycle for lesson/render jobs |
| Protocol | Versioned interfaces, typed identifiers, structured errors, explicit request/response data | Use a versioned C-compatible lesson and scene protocol; reject unknown versions and malformed values |
| Platform | Host process launch, confinement/pre-exec hooks, process identity and deployment integration | Keep platform-specific sandboxing outside the deterministic core; make platform guarantees conditional on actual OS support |
| CLI and SDK | Operator launch/configuration and clients of public interfaces | Keep one small authoring CLI and a stable C ABI; do not make user interfaces depend on core internals |
| Model services | Model-provider boundary, streaming conversation, tool use, sub-agent orchestration | Optional future service only; model output is untrusted draft material and cannot authorize, validate, or publish a factual claim |
| Shell and files | Filesystem and shell tools, project/workspace access, diffs | Use explicit read/write scopes for source material and output directories; never give a planner ambient filesystem authority |
| PDF and web | PDF and web interfaces plus provider programs | Useful as source-ingestion concepts; QCOS must preserve source digests and page-level citations and make network access optional |
| Approvals | Human approval interface and protected-action workflow | Require teacher review before factual narration or publication; no model-generated approval |
| Conversation and sessions | Conversation service and persistent session records | Carry authoring context separately from authority; session memory cannot override current source evidence or policy |
| Memory | Separate memory interface and read/write pipelines with citation-oriented context | Use an optional, inspectable project notebook; every retained fact links back to a source and never becomes authority |
| Skills and prompts | Skills, plugin development, prompt composition | Keep templates and lesson recipes versioned and reviewable; they are content, not executable authority |
| Discovery and explore | Search runs, delegated workers, research plans, findings and candidates | Adapt as bounded research tasks with provenance; no autonomous addition of unchecked claims |
| Swarm | Parallel exploration over shared work items | Optional parallel source-analysis feature; workers remain isolated and results are proposals requiring deterministic validation and teacher review |
| Lean and prover | Confined proof candidates and external Lean verification | Potential route for selected formal derivations; a proof counts only when the verifier accepts it against the exact statement |
| Suggestions and diffs | Proposed changes and reviewable project diffs | Use for suggested lesson edits, never as silent mutation of approved facts |
| Publishing | Publication rules and release checks | Adapt release gates, artifact manifests, and human confirmation; do not port provider-specific publishing integration into the core |
| MCP and web adapters | External tool/service bridges | Keep outside the core and disabled by default in an offline workflow |
| UI | User-facing program | Apply separation from policy; interface displays decisions but cannot forge their receipts |
| Tests and architecture checks | Workspace, cross-service, sandbox, recovery, and boundary tests | Adopt dependency-direction tests, failure-path tests, and whole-workflow witnesses for QCOS's own implementation |

## What to apply to the rebuilt core

1. **Mechanism/policy separation:** the C core enforces bounds and authority;
   Lisp lesson policy and UI choices remain explicit callers.
2. **Capabilities over ambient access:** a lesson job receives only selected
   source pages, output locations, and allowed operations.
3. **Untrusted proposals:** extracted text, models, plug-ins, and workers may
   suggest content but cannot grant themselves authority or mark it verified.
4. **Bounded lifecycle:** every job has limits, cancellation semantics,
   terminal outcomes, and a receipt; retries cannot multiply budgets silently.
5. **Protocol-first interfaces:** each language exchanges versioned records,
   not private structures or implicit process state.
6. **Independent verification:** trusted outcomes come from the C validator,
   numerical witnesses, formal checkers where used, and human review.
7. **Failure is explicit:** unavailable PDF features, fonts, audio, codecs, or
   sandbox features yield named errors, not incomplete success-shaped output.

## What not to copy

- Do not transplant the 52-crate agent runtime into the video product.
- Do not make a cloud model, network connection, database, or external
  provider a requirement for the deterministic core.
- Do not treat prompts, skills, memories, role names, or model text as access
  control.
- Do not claim that a process is sandboxed merely because the platform layer
  has a sandbox interface; test the actual deployment environment.
- Do not discard the imported study source or its notices until the user
  approves cleanup and every adopted rule has a local implementation/test.

## Reference map

Start with the bundle's [README](third_party/open-math-harness-main/README.md),
[architecture and contributor rules](third_party/open-math-harness-main/AGENTS.md),
workspace [Cargo manifest](third_party/open-math-harness-main/Cargo.toml), and
[license](third_party/open-math-harness-main/LICENSE). The source is reference
material only; the QCOS application does not currently link any workspace
crate.
