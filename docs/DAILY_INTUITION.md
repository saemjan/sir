# Daily intuition log (newest first)

One entry per working day, written BEFORE the code it drives (rule in `docs/STANDING_ORDERS.md` section 2).
Each entry: books and sections read, equations and invariants, code patterns, failure modes, and what changed in our code.
"Verified" means we read it in the project copy or ran it; "planned" means a design that no test has run yet.

## 2026-12-05: work-time layout handoff

Work item: add a deterministic, versioned lesson timeline and workflow matrix
to the existing local review package. This is a planning artifact, not a claim
that MTM, VTM, PTM, or FTM adapters are already running.

Books read:
- `book/OS/Quantum Cognitive Operating System.txt`, the full local document:
  the separation of meaning, representation, execution, and hardware; bounded
  working/episodic memory; and the proposed validation ladder. This is the
  owner's architecture specification, not evidence that every described
  subsystem is implemented.
- `book/OS/A_Local_Time_Management_System_Assp.pdf`, pp. 1-6, §§1-7:
  source timestamps, local elapsed-time counters, synchronization validity,
  timestamp/alarm/stopwatch facilities, and the design/verification approach.

### Equations and invariants

- The QCOS specification states `MEANING != REPRESENTATION != EXECUTION !=
  HARDWARE`; an animation timeline therefore remains a presentation record,
  not a physics result or approval.
- The LTMS uses a 32-bit coarse and 22-bit fine elapsed-time counter. Its
  synchronization status is observable, and source timestamping avoids
  confusing delivery latency with event time. The LTMS is not a lesson-work
  scheduler; no spacecraft-time behavior is being claimed here.
- Planned lesson-time invariant: for total duration `T` milliseconds and
  cumulative narration word count `C_i` out of `W`, segment boundary
  `b_i = floor(T * C_i / W)`. The first boundary is 0, the final boundary is
  exactly `T`, and adjacent segments share a boundary.

### Code patterns and failure modes

- Preserve the current validated request and its word-count beat weights;
  use integer boundaries for a gap-free schedule and keep the original
  request/source hashes in the package.
- Keep each engine's status distinct. A scheduled step is not an engine
  receipt; absent adapters, missing evidence, and human review remain explicit.
- Do not borrow the LTMS's hardware synchronization mechanisms for lesson
  timing. A render's playback clock is not physical time, and guessed engine
  runtimes would be misleading.

### What changed in code

Implemented `tools/work_time_matrix.py` and wired its integer-millisecond
boundaries into both CSV beats and captions. The review package now contains
`work_time_matrix.json` plus a dependency-free
`unified_space_time_matrix.json`: five scene/presentation/order axes, explicit
engine status lanes, and illustrative quaternion, octonion, and complex
Hilbert values. Physical time remains unmodeled and imaginary time is
symbolic-only; the worldline is a presentation path. FTM, VTM, MTM, Lisp, and
the lesson-route C17 scene gate remain explicitly `not_integrated`; RTM's
exact-alias resolution is hash-linked when the topic route is used, while
direct requests show `not_recorded`. PTM is `not_requested` because request
schema v1 has no program-trace input. These are planning artifacts, not
engine receipts or release gates; render and draft-review policy is unchanged.

Verified: work-time matrix tests (3), unified matrix tests (6), lesson request
tests (7), lesson pipeline tests (10), topic route tests (4), Python syntax
checks, and `git diff --check` all pass. The local renderer was not run; tests
confirm its missing Manim dependency remains a reported blocker.

## 2026-11-02: first multi-language video vertical slice

Work item: connect the bounded scene contract, lesson beats, projectile witness,
renderer, and video packaging without claiming teacher review or narration.
Read `SaemPhysics_AI_Animation_Studio_Textbook-1.pdf`, pp. 2-3 (incremental
milestones, vertical-slice definition and done criteria), p. 10 (scene
specification and one-scene/one-job), p. 12 §§9.1-9.4 (separate model from
drawing, compare to known solutions, check boundaries/units, avoid false
precision), and p. 13 §§10.3-10.5 (scene-timed captions, aspect ratio, export
verification).

### Equations and invariants

- Preserve the existing ideal-projectile model in
  `numerics/fortran/projectile.f90`:
  `x(t)=v0 cos(theta)t`,
  `y(t)=v0 sin(theta)t - g t^2/2`.
  This is the explicitly idealized constant-gravity, no-drag model; displayed
  time/space scaling must not imply a measured trajectory.
- For any accepted scene, `frame_count = ceil(duration_ms * fps / 1000)`;
  every coordinate, object count, frame range, and wire byte is bounded before
  a renderer sees it.
- Physics samples are computed independently from their drawing, then the
  C17 scene validator accepts or refuses the whole bounded record; the renderer
  cannot change the math or mark the preview reviewed.

### Code patterns and failure modes

- Use the book's vertical-slice sequence: plan, calculate, validate, render,
  inspect/export. Keep every stage inspectable and deterministic.
- Lisp's finite lesson beats label scene phases; Fortran emits the trajectory;
  Python checks it against the independent reference; C17 validates/encodes
  scene bytes; Rust renders; C++/C# preflight the existing core door.
- A missing compiler, invalid beat plan, model mismatch, malformed wire
  record, or failed encoder must be an explicit error. Narration remains
  absent and the video is labeled preview until a teacher records/reviews it.
- Distinguish slow-motion/illustrative visual timing from physical seconds;
  avoid false precision and never synthesize an authority-shaped approval.

### What changed

Implemented `tools/projectile_video.py` and the `projectile-preview` Make
target. The vertical slice preflights the C++ core through its C# facade,
requests finite Lisp concept beats, compares bounded Fortran samples against
Python, builds a 120-object QCS1 scene through the C17 validator, renders
deterministic Rust RGB frames, and asks FFmpeg to package exactly 120 silent
frames. It writes an `UNREVIEWED PREVIEW` manifest with the equation/model
limits and output hash. The existing Rust source-map SVG route remains
available to the PDF authoring tool.

Verified locally: C17 scene/media regression tests, focused Python physics and
QCS1 tests, the C#-to-C++ boot gate, and Python syntax/CLI checks. End-to-end
MP4 generation was not run: SBCL, gfortran, Cargo, FFmpeg, and FFprobe are
unavailable here. The command reports missing prerequisites explicitly; do
not describe a generated video or the slice as reviewed/publish-ready.

## 2026-11-01: the monitor core, atomics, PMP, the door

Work item: make the sovereign kernel fit the real "+1" core and design the door to Linux.
Books read, from the project copies (not only the repo clones): `riscv-privileged.pdf` (ratified 20250508) section 3.7 and chapter 6 (Smepmp);
`riscv-unprivileged.pdf` (ratified 20250508) sections 13.2, 13.3, 15.2, 16, 17.1 and appendix A.5;
`FU540-C000-v1.0.pdf` sections 1, 3.4 to 3.7, 4.4, 4.9, 5, 6, 9, 11, 12, 18, 25 (read 2026-10-31);
`linus.pdf` (Torvalds, Helsinki 1997) sections 1, 2, 3, 4.1, 4.3, 4.4, 5.1.

### Equations and invariants

1. NAPOT region of 2^k bytes (k >= 3) at base b (b a multiple of 2^k): `pmpaddr = (b | (2^(k-1) - 1)) >> 2`. For k = 3 this is `b >> 2`; the number of trailing ones is k - 3. (privileged 3.7.1.1, Table 19)
2. TOR: entry i matches y with `pmpaddr[i-1] <= y < pmpaddr[i]` (addresses shifted right by 2); entry 0 uses lower bound 0; if `pmpaddr[i-1] >= pmpaddr[i]` it matches nothing.
3. Priority (3.7.1.3): the lowest-numbered entry that matches ANY byte of an access decides, and it must match ALL bytes or the access fails. No match: M-mode succeeds; S/U fails when at least one entry exists.
   Consequence (derived, not stated in the book): a locked NAPOT catch-all with RWX = 000 at the highest index is default-deny for M-mode without Smepmp.
4. L bit (3.7.1.2): locks the entry (and `pmpaddr[i-1]` if the entry is TOR) until hart reset, and enforces the permissions on M-mode too. Setting L locks even when A = OFF.
   Granularity: write all ones to `pmpaddr0`, read back, G = index of the lowest set bit, grain = 2^(G+2) bytes.
5. Smepmp (chapter 6): CSR `mseccfg` at 0x747. MML (bit 0) and MMWP (bit 1) are sticky until PMP reset; RLB (bit 2) is locked once cleared with any L set.
   With MML: L = 1 means "M-mode only", L = 0 means "S/U only". LRWX = 0010 is a shared region that M-mode may read and write and S/U may only read.
   That is a hardware one-way channel: our RESPONSE ring (monitor writes, Linux reads). LRWX = 0011 is read/write for both: our REQUEST ring (Linux writes; the monitor treats it as hostile input anyway).
   After MML is set, an executable M-only rule cannot be added: set code regions before MML, or with RLB during boot.
6. Constrained LR/SC loop (unprivileged 13.3): at most 16 instructions in sequence; between LR and SC only base-I instructions with no load, store, backward jump, taken backward branch, JALR, FENCE or SYSTEM;
   the retry code may branch backwards; SC has the same address and size as the latest LR; the region must have the eventuality property.
   Guarantee: livelock-freedom only (not starvation-freedom). Our "lock-free on many harts" claim rests on this, so it must be checked from the object code.
7. CAS from LR/SC (Listing 2): `lr.w t0,(a0); bne t0,a1,fail; sc.w t0,a2,(a0); bnez t0,cas`, four instructions when inlined.
8. Ordering maps (A.5, Tables 89 to 92): acquire load = `l; fence r,rw`; release store = `fence rw,w; s` (C/C++), Linux uses `fence.tso; s`;
   fully ordered RMW = `amo.aqrl` or `lr.aq; op; sc.aqrl`; `smp_wmb = fence w,w`; `smp_rmb = fence r,r`; `dma_*mb` the same on coherent DMA.
   All memory operations are single-copy atomic; an aligned AMO is one operation that is both load and store; a misaligned access may be split into pieces of any size (17.1).
9. Zacas (chapter 15): `amocas.w/d/q` need the PMA level AMOCASW/D/Q on the region (15.2). Zabha (chapter 16) adds byte and halfword AMOs; without it a byte flag costs a word-sized LR/SC emulation.
   That is why our `atomic_flag` journal lock compiled to `lr.w.aq / sc.w`.
10. FU540 E51 (manual 3.4, 3.5, 25.2, 25.3, 25.6): no data cache; `lr` and `sc` raise an access exception on DTIM and other uncached regions; AMOs work on DTIM and the peripheral region;
    ROCK-3: acquire/release ordering of AMOs is wrong on the E51 (use `.aqrl`); ROCK-2: the high 24 address bits are sometimes ignored (never rely on a trap for a wild pointer);
    CCACHE-1: treat every uncorrectable L2 ECC failure as fatal (our FREEZE).
11. FU540 PMP is the v1.10 kind: 8 entries per hart, no `mseccfg`. Locked entries are the only way to bind M-mode. DMA masters (Ethernet GEM, PDMA) are NOT checked by PMP and there is no IOMMU:
    a compromised Linux that can program them can write any physical memory. Custom silicon needs an IOPMP (planned).
12. Torvalds' thesis: three design goals simplicity, efficiency, compatibility, later portability (sections 2, 6); the virtual machine layer so common code never sees hardware (1, 2.4);
    fixed-size types and explicit byte order and alignment (4.1); the Alpha port broke code that used bytes as atomic flags (5.1); lock-free structures named as the alternative to locks (4.4.1);
    MPP: one OS image per node, distribution by message passing in user space, nodes need not run the same OS or hardware (4.4.2); Linux running on top of another kernel (Mach, L4) is an established design (1).

### Code patterns

- Single producer, single consumer ring: write the slot, store-release the tail; consumer load-acquires the tail, reads the slot, store-releases the head. Free-running counters, power-of-two capacity. No read-modify-write needed, so it works on the E51.
- Single-hart profile: relaxed load, compare, relaxed store. No `lr`, `sc`, `amo` or `fence` instruction at all.
- One header (`cos_atomic.h`) is the only place the kernel touches atomics, so a profile is one switch, not an edit of every file.

### Failure modes the books warn about

- A byte used as an atomic flag (thesis 5.1; Zabha rationale).
- An unconstrained LR/SC loop may never succeed on some implementations (13.3).
- A misaligned store may become partly visible even though another part faults on PMP (3.7.1.3).
- PMP does not see DMA (FU540, no IOMMU).
- A PMP rule that is not locked is ignored by M-mode firmware (v1.10).

### What changed in our code because of this entry

- `core/c17/cos_atomic.h` (new): the only file that touches an atomic. Profile `COS_SINGLE_HART=1` is relaxed load, compute, relaxed store (equation 12's Alpha lesson and equation 10's E51 facts); profile 0 is the old C11 code, memory orders unchanged.
  Proof: default objects byte-identical (8 of 9), the journal object changed on purpose; one-hart objects hold no `lr`, `sc`, `amo`, `fence`.
- `cos_journal.c`: the lock is a 32-bit word with `exchange` (thesis 5.1: never a byte as an atomic flag; Zabha rationale, equation 9). 27 to 18 atomic instructions, 2816 to 2662 bytes. In the one-hart profile a re-entrant call returns the new `COS_E_BUSY` (21).
- `tools/check_riscv.py`: constrained-loop verifier from equation 6 (7 loops, longest 4 of 16; the checker is tested against 13 seeded violations); `-mstrict-align` pinned (FU540: misaligned accesses trap); one-hart object set and image.
  A surprise from this reading-and-checking loop: a linked image without `.riscv.attributes` shows A, M and C instructions as `<unknown>`; the checker now passes `--mattr`.
- `tools/check_c17.py`: atomics-only-through-the-header rule; every source built in both profiles under gcc and clang; one-hart test variants (`sh-O2`, `sh-clang-O2`, `sh-asan`); 33 checks, full run green.
- Tests: threads replaced by a re-entry test (journal) and sequential workloads (pool, core) in the one-hart build.
- Not changed, deliberately: PMP, Smepmp, the door and the OTP counter are designs only (`docs/RISCV_QCOS.md` sections 3 to 5); the lock's spin loop stays a plain test-and-set (a test-and-test-and-set refinement needs `cache & structure.pdf` read first).

### Next reading (planned)

- THE ASSEMBLY LAYER (the user's request of 2026-11-01 22:25 and the updated project instructions): `QCOS Compiler by SaemLabs.PDF` (their baseline: direct binary emitter, Zone 0 on register nodes, exporter and boot vector, CPU simulator),
  `HandP_RISCV(1..3)` (instruction formats and encodings), `riscv-unprivileged.pdf` (base ISA encodings), and the machine-readable `riscv-opcodes`. Also new in the project: `Digital_Design_and_Computer_Architecture_RISC (Sarah_Harris)`,
  `students digital guide - mit computer structure`, `Introduction to Assembly Language Programming`, `Programming_from_the_Ground_Up` (x86 assembly: useful for what an assembler is and does, not for RISC-V encodings).
- SIR parsing (strict JSON into a static node arena): `mit6_042js15_textbook.pdf` (recursive data types, structural induction), `Juhasz Modern C in embedded systems.pdf` (static memory patterns).
- Journal and receipts: `Principles of Computer System Design 2 mit.pdf` (all-or-nothing and before-or-after atomicity).
- Lock spin and false sharing: `cache & structure.pdf`, `HW Performance software system mit.pdf` (before changing the journal lock to test-and-test-and-set).
