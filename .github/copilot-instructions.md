# Workspace coding workflow

Use the local implementation, its tests, and the project documentation as the
source of truth. The [fork reference map](../docs/GITHUB_FORK_WORKFLOW.md)
records all `saemjan` forks and points to the ones relevant to a task. The
[video workflow](../docs/VIDEO_WORKFLOW.md) distinguishes working capabilities
from the planned lesson-production and Google Cloud pipeline.

## Using fork repositories

- Consult only the references relevant to the task; do not clone or download all
  forks. Large compiler and operating-system trees are reference material, not
  workspace dependencies.
- For Rust, Fortran, or Lisp work, inspect the matching local sidecar and its
  callers/tests first, then consult the corresponding fork when it answers a
  concrete implementation question. Use `gh` to inspect targeted files or
  repository metadata; do not send workspace source to GitHub.
- Treat fork contents as upstream reference, not as code already integrated
  into QCOS. Do not copy substantial source; preserve attribution and license
  notices if an explicitly requested reuse is appropriate.
- Check the language/runtime boundary before applying examples. In particular,
  MIT Scheme and SchemeCourse are Scheme references, while the current lesson
  planner is Common Lisp and runs with SBCL.
- Keep claims about fork behavior tied to inspected source or documentation;
  repository names and descriptions alone are not evidence of implementation
  details.

## QCOS language and rendering workflow

- Keep responsibilities aligned with [QCOS/README.md](../QCOS/README.md):
  Lisp plans symbolic lesson beats, Fortran supplies bounded numerical
  witnesses, Rust renders the validated QCS1 scene, and C17 validates/encodes
  the scene contract.
- Preserve the current pipeline and its explicit unreviewed-preview boundary.
  Do not describe a preview as a cited, narrated, or publish-ready lesson.
- For renderer growth, evolve a versioned shared scene contract and the Rust
  renderer; do not create divergent renderers in Lisp, Fortran, and C.
- Keep evidence citations, independent numeric checks, artifact probes, and
  human approval as explicit stages. Cloud execution does not bypass them.
- For cross-language changes, run the focused Python tests and, when the
  required native tools are available, run
  `make -f Makefile.mk projectile-preview`. The preview requires the compilers,
  SBCL, .NET, FFmpeg, and FFprobe described in the QCOS README; report missing
  tools rather than silently skipping the render.
- Keep generated media and build outputs in ignored output directories. Do not
  add generated binaries or large upstream trees to source control.
