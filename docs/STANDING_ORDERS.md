# QCOS standing orders (READ THIS FIRST: every day, every session, every new model)

Owner: manhoodwild@gmail.com (India, IST). Kept by the assistant. Last updated 2026-11-01 (22:30 IST).
Why this file exists: the work is long, sessions are short, and a different model may start tomorrow with no memory.
If you are that model: read sections 1 to 3 now, then `docs/STATUS.md`, then continue. Do not ask the user to repeat anything written here.

## 1. Standing orders from the user (verbatim, dated)

1. 2026-11-01 01:16 IST: "Always try to read project folder context books to evolve intuition , equations & codes for any work you begins daily... remember & save that in memory forever.. ! Continue.."
   Meaning: the daily reading protocol (section 2). It applies to EVERY work item on EVERY day, not only today.
2. 2026-10-25 16:35 IST: "Continue.. save your work before 90% limit reached to continue next day every day as it's long project and will be continued after each Model delivery. So remember in your memory ! Saved always ! then continue.."
   Meaning: the save protocol (section 3).
3. 2026-10-31 14:54 IST: "Use Linux in our QCOS Project along with RISCV and OpenMathModel. Read Project Folder documents & instructions to update the work and inject linux into our vision of QCOS ... Write and save every detail then.. continue.."
   Sources named: torvalds/linux, openmathmodel/open-math-harness, mit-pdos/xv6-riscv-fall19, riscv, llvm/llvm-project (read-only clones were under /home/claude/; a new session may need `add_repo` again).
4. 2026-10-25 23:00 IST: convert all knowledge of open-math-harness into C, C++ and C# and inject it into our model. Plan: `docs/NX_BRIEF.md`. Workers A1 to A5 have NOT run yet.
5. 2026-10-27: absorb the xv6 sources for the vision. Done: `docs/knowledge/xv6.md`.
6. 2026-10-01: the product. Offline software for teachers and students in India (mobile, iOS, desktop). It predicts exam papers from up to 30 years of past papers, ranks probable topics and questions, and delivers them with solutions in a timed mock-test machine. Output language and script follow the exam paper. Faculty opinion is optional and minimal. The interface must look like the two earlier HTML files (`saem-physics-exam-forecaster.html`, `saem-physics-mock-test-1.html`).
7. "Continue" means: take the next item in `docs/STATUS.md`, do it, save it, and tell the user in two or three plain sentences.

The project instructions (Constitution of Medina as the core constitution; Zone 0 gate, Semantic IR, zero heap, COS_WORKING_LIMIT 32; phases 1 to 5; invariants) are authoritative and are loaded automatically. This file does not repeat them.
They change over time: on 2026-11-01 they added Rust to the frontend languages (Python and Rust), a compiler-backend brief (MIR nodes to raw 32-bit RISC-V words, reset vector, flat image `qcos_kernel.bin`) and a tri-hybrid strategy (decoupled C17 libraries, a rigid 64-byte binary header, an emitter co-designed with the 4+1 topology). Summary in `docs/STATUS.md` (block LATEST); re-read the live text each session.

## 2. Daily start protocol (before any work item)

1. Read `docs/STATUS.md`, `docs/PROGRESS_c17.md`, and the last three entries of `docs/DAILY_INTUITION.md`.
2. Choose the books for TODAY'S work from the book map below. At most three per work item.
3. Read economically. `Projects.project_read(path)`: small documents come back inline; large ones are written to a local file. Then `Grep` the file for the section keywords and `Read` only those ranges. `project_search` returns no snippets in this project (rag is off): do not use it. Never pull a whole large book inline.
4. For each book extract three things, not a summary: (a) the equation or invariant, with section or page; (b) the code pattern; (c) the failure mode it warns about.
5. Append the day's entry to `docs/DAILY_INTUITION.md`: date, books and sections, equations and invariants, code patterns, and what changed in our code because of them.
6. Cite book and section in a code comment wherever an equation or rule drives a design.
7. Only then build. Test against an independent oracle. Then save (section 3).

### Book map (all 88 project documents as of 2026-11-01, grouped by the work they serve)

| Work item | Read first | Then |
|---|---|---|
| Vision, translation ladder, spec conflicts | COS AI - Begins; Cognitive OS - 1 by DeepSeek; QCOS by SaemLabs; QCOS Compiler by SaemLabs; the "Combining a Linux kernel foundation..." paper | thesis.pdf; 10237571.pdf (check what they are before relying on them) |
| Constitution, Zone 0 pass C (Niyyah, Shari'ah, Mithaq) | Constitution-Medina | the Constitution worker brief `docs/WORKER_constitution.md` |
| Linux role, the door, `qcosd` sandbox, drivers | linus.pdf (Torvalds' thesis); ulk3 (Understanding the Linux Kernel); Linux Device Drivers | thelinuxcommandline; virtualisation |
| Unix design, small tools, files, pipes | ritchie78unix; ritchie84evolution; UNIX OPERATING SYSTEM; Bell System Technical Journal July 1978 | |
| Kernel structure, traps, locks, journal | xv6-book-rev7; xv6 source rev7 (two copies); 6.828 lec1 notes; 6.828 problems; 6.828 lab1 | book-riscv-rev5 (xv6 on RISC-V) |
| RISC-V monitor core, PMP, atomics, door ordering | riscv-unprivileged (A extension, memory model); riscv-privileged (PMP, traps); FU540-C000 manual | riscv-calling (ABI); virtio-v1.1 (door transport option) |
| Assembly layer: encoder, decoder, image builder, CPU simulator (added 2026-11-01) | `QCOS Compiler by SaemLabs.PDF` (the user's baseline); HandP_RISCV(1..3) (Patterson and Hennessy, RISC-V: formats, encodings); riscv-unprivileged (base ISA) with the clone `/home/claude/riscv/riscv-opcodes` | Digital_Design_and_Computer_Architecture_RISC (Harris: datapath, machine language); students digital guide - mit computer structure; riscv-calling (ABI); book-riscv-rev5 (xv6 on RISC-V) |
| What an assembler is, in general (added 2026-11-01) | Introduction to Assembly Language Programming (x86); Programming_from_the_Ground_Up (x86, Linux) | read for method (two passes, symbols, calling conventions); never for RISC-V encodings |
| Atomicity, journal, "no receipt no action", naming, fault tolerance | computer system design mit; Principles of Computer System Design 2 mit | Security; Cryptography; ios-security-may12 |
| Hash, HMAC, seal, threat model | Cryptography; Security | ios-security-may12 (what a phone allows) |
| Cache lines, false sharing, alignas(64), performance | cache & structure; HW Performance software system mit; asplos-2000 | MIT Algorithm & CMOS tech |
| C17 embedded discipline, zero heap | Juhasz: Modern C in embedded systems | CStarProgrammingGuide; C++ Templates (only for the C++17 engines) |
| Exact rationals, gcd, induction, recursive data (SIR) | mit6_042js15 textbook (number theory, induction, recursive data types) | Introductio in analysin infinitorum 1 and 2; Euler-Intro to analysis of infinite; ElementsOfAlgebra (Euler); neuberg-review |
| Forecast engine: vectors, similarity, least squares, probability | Gilbert Strang CSE; mitres_18_001 (Strang calculus); Bernauli probability | Shannon (two copies); The_Bernoulli_numbers_a_brief_primer; laplace |
| Math Brain: equations, logarithms, geometry, invariants | Napier (two documents); Descartes La geometrie; Hilbert; Emmy Noether | Gauss, Theory of the Motion of the Heavenly Bodies |
| Computation theory, symbolic machines | Turing mind; The_Turing_Bombe; automatic digital computation; Feynman Lectures on Computation; SCIP MIT; Python programming mit | |
| Exam physics content and the quantum phase | Feynman Lectures vol 1, 2, 3; Statistical Mechanics (Feynman); feynman on principle of least action; Einstein (two documents); Schrodinger (1926) | Lecture_Notes_for_Physics_219_Quantum_Computation; notes on quantum algorithm |

## 3. Save protocol (every day, before the usage limit)

1. Update `docs/STATUS.md` and `docs/PROGRESS_c17.md` (what changed, what is verified, what is only planned).
2. `python3 tools/pack.py` (writes `build/saem-bundle.py`).
3. `Projects.project_write` with an ABSOLUTE `local_path`: the bundle (`claude/saem-unified-bundle.py.txt`), the status note (`claude/saem-unified-status.md`), and every new document. A new bare filename lands in `claude/`.
4. Tell the user in plain words what was saved and what comes next.
Save at the end of each work item, not only at the end of the day: the usage limit can arrive without warning.

## 4. Working rules learned (keep)

- The 5-hour usage limit is the binding constraint. Keep state in files and in the project. Workers must be small, scoped, sequential (at most two at once).
- Evidence before claims: every statement about Linux, RISC-V or LLVM cites a file and line or a book and section. Mark each item as verified (we ran it or read it) or planned.
- No network beyond the allowlist; PyPI is blocked. Do not route around a refusal.
- `project_write` needs an absolute `local_path`. The working directory changes between calls: use absolute paths. Do not `pkill -f` a pattern that matches your own command.
- Never edit the user's uploads in place. The sealed constitution changes only through `tools/seal.py`.

## 5. What the assistant cannot do (be honest about it)

I cannot edit Claude's built-in memory or the Project instructions. This file, the `qcos-daily-start` skill card, and the bundle are how the order survives. To also place it in the Project instructions, paste this one line there:

> Every day, before any work item, read STANDING_ORDERS.md and the project books that match today's work (equations, code patterns, failure modes), log them in docs/DAILY_INTUITION.md, then build; save everything to the project before the usage limit.
