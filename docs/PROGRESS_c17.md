2026-12-05 video-workflow handoff: the authored lesson route now emits a
planning-only work-time matrix; the same exact millisecond schedule drives CSV
beats and estimated captions. No C17 source changed. The lesson route still
does not call the C17 scene gate or the FTM/VTM/MTM bundles; see
docs/VIDEO_WORKFLOW.md and the dated handoff at the top of docs/STATUS.md.

2026-10-27 design done: docs/knowledge/xv6.md, docs/ARCHITECTURE.md. Code in core/c17 NOT started yet. Next: cos_limits.h, cos_status.h, cos_sha256, cos_pool, cos_regs, cos_journal, cos_gate, cos_seal, cos_core; tests in core/tests/c17_*_test.c; tools/check_c17.py.
2026-10-28 done and tested: cos_limits.h, cos_status.h, cos_sha256 (NIST + RFC 4231 vectors, 11 checks), cos_pool (lock-free, generation handles, 34 checks incl. 4 threads). Next: cos_regs, cos_wal, cos_journal, cos_gate, cos_seal, cos_core, tools/check_c17.py.
2026-10-30 C17 sovereign kernel v0 COMPLETE and checked: `python3 tools/check_c17.py` = 18 check groups, all pass, about 20 s. Added since 10-28: cos_regs (893 checks),
cos_wal (165, power cut at every write), cos_journal (216), cos_gate (77 checks; 21 million UTF-8 buffers vs an independent validator; every code point vs Python's
Unicode database; found and fixed a real gap of 55 Indic/Arabic extension characters that would have refused their joiners), cos_seal (C digest = Python tools/seal.py),
cos_core (186 checks: refuses to start on wrong tables or key or without a first receipt; freeze on one changed byte; quarantine after 8 rejects IN A ROW, survives restart by
replaying the journal, lifted only by a journaled approval whose name passes Zone 0; journal monitor; power cuts at every write; threads). Reference: docs/KERNEL_C17.md.
Next: SIR (semantic IR: exact rationals, zero-copy tokenizer into a static arena, independent exact checker), then hook the gate in front of the C++ door, the C header and
C# interop (verify compiler availability), the Constitution of Medina (docs/WORKER_constitution.md) sealed through tools/seal.py, nucleus injection (docs/NX_BRIEF.md).
2026-11-01 E51 single-hart atomic profile DONE and proven: `core/c17/cos_atomic.h` is now the only file that touches an atomic; `COS_SINGLE_HART=1` emits no lr/sc/amo/fence (E51 has no data cache, lr/sc fault on uncached memory); default objects byte-identical except the journal lock (atomic_flag byte to a 32-bit amoswap, 27 to 18 atomic instructions); new status COS_E_BUSY=21 (re-entry refused, tested 24/24); `check_riscv.py` 13 checks incl. a constrained-LR/SC-loop verifier (7 loops, tested against 13 seeded violations) and `-mstrict-align`; found that a linked image without .riscv.attributes disassembles A/M/C instructions as <unknown>. `check_c17.py` 33 of 33 (full run: O0/O2/O3/clang/asan/tsan plus one-hart variants); fixed an unused variable in the rat test that only clang -O2 caught. Docs: docs/RISCV_QCOS.md, docs/LINUX_QCOS.md, docs/knowledge/{linux,riscv_llvm}.md. Next: the assembly layer (see STATUS), SIR steps 3-4.
