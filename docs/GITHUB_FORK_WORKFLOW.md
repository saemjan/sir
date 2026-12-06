# GitHub fork reference workflow

The `saemjan` GitHub forks are a reference library for implementation
questions, not dependencies to import wholesale. This map is based on the
repository names and descriptions returned by GitHub; inspect a repository's
current documentation and source before relying on any particular behavior.
Use the narrowest relevant reference, keep QCOS's local code/tests authoritative,
and do not clone all forks into this workspace.

## Language and compiler references

| Fork | Useful reference area |
|---|---|
| [rust](https://github.com/saemjan/rust) | Rust language/compiler implementation and standard-library questions |
| [lfortran](https://github.com/saemjan/lfortran) | Fortran compiler behavior and language compatibility |
| [mit-scheme](https://github.com/saemjan/mit-scheme) | Scheme implementation/runtime behavior; not Common Lisp |
| [SchemeCourse](https://github.com/saemjan/SchemeCourse) | Scheme/SICP exercises and examples; not the current SBCL planner |
| [llvm-project](https://github.com/saemjan/llvm-project) | LLVM tooling, code generation, and compiler infrastructure |
| [gcc](https://github.com/saemjan/gcc) | GCC compiler/toolchain implementation and diagnostics |
| [cpython](https://github.com/saemjan/cpython) | Python runtime and standard-library behavior |
| [julia](https://github.com/saemjan/julia) | Julia language/runtime and numerical-computing references |
| [swift](https://github.com/saemjan/swift) | Swift language/compiler references |

## Math, rendering, and application references

| Fork | Useful reference area |
|---|---|
| [open-math-harness](https://github.com/saemjan/open-math-harness) | Math workflow and capability-boundary patterns; imported material is separately documented in [QCOS/CAPABILITIES.md](../QCOS/CAPABILITIES.md) |
| [manim](https://github.com/saemjan/manim) | Existing animation-engine behavior and visual-design comparisons; QCOS's native renderer remains separate |
| [MIPS](https://github.com/saemjan/MIPS) | MIPS simulator and computational model references |
| [Qwen3-Coder](https://github.com/saemjan/Qwen3-Coder) | Code-model implementation/reference material; not a trusted source of QCOS facts |

## Systems and architecture references

| Fork | Useful reference area |
|---|---|
| [linux](https://github.com/saemjan/linux) | Linux kernel and systems interfaces |
| [xv6-riscv](https://github.com/saemjan/xv6-riscv) | RISC-V teaching OS and kernel concepts |
| [xv6-riscv-fall19](https://github.com/saemjan/xv6-riscv-fall19) | Historical xv6 lab implementation and exercises |
| [termux-app](https://github.com/saemjan/termux-app) | Android terminal application and packaging |
| [fractal](https://github.com/saemjan/fractal) | Microarchitecture reverse-engineering OS concepts |
| [mit_6.004_computation_structures](https://github.com/saemjan/mit_6.004_computation_structures) | Computation structures course materials |
| [MIT6.004BetaArchitectureInVerilog](https://github.com/saemjan/MIT6.004BetaArchitectureInVerilog) | Beta architecture and Verilog implementation references |
| [The-Mippits](https://github.com/saemjan/The-Mippits) | MIPS instruction-subset interpreter reference |

## Practical use

1. Start with the local implementation and the narrowest relevant test.
2. Select a fork above only when it can answer a specific question. Inspect its
   README, license, and relevant source files through GitHub rather than
   fetching its full history.
3. Apply project-specific contracts and tests; upstream examples do not
   replace QCOS validation or establish lesson facts.
4. For a cross-language preview, use
   `make -f Makefile.mk projectile-preview`. The current preview joins the
   Common Lisp planner, Fortran numerical sidecar, C17 scene validator, and
   Rust renderer, then packages the silent, unreviewed output with FFmpeg.
   Tool requirements and limitations are documented in [QCOS/README.md](../QCOS/README.md).

Refresh the inventory when needed with:

```bash
gh repo list saemjan --fork --limit 100 --json name,description,url,defaultBranchRef
```
