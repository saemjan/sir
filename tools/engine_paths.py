"""Canonical paths for the native language engines."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
RUST_ROOT = ROOT / "graphics" / "rust"
RUST_MANIFEST = RUST_ROOT / "Cargo.toml"
RUST_BINARY = RUST_ROOT / "target" / "release" / (
    "qcos_graphic.exe" if sys.platform == "win32" else "qcos_graphic")
LISP_PLANNER = ROOT / "planner" / "lisp" / "lesson_planner.lisp"
FORTRAN_SOURCE = ROOT / "numerics" / "fortran" / "projectile.f90"
