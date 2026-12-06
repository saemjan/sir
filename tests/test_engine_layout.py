import unittest

from tools.engine_paths import (
    FORTRAN_SOURCE,
    LISP_PLANNER,
    RUST_MANIFEST,
    RUST_ROOT,
    ROOT,
)


class EngineLayoutTests(unittest.TestCase):
    def test_native_engines_live_in_their_architecture_folders(self):
        expected = {
            "planner/lisp/lesson_planner.lisp": LISP_PLANNER,
            "numerics/fortran/projectile.f90": FORTRAN_SOURCE,
            "graphics/rust/Cargo.toml": RUST_MANIFEST,
        }
        for relative_path, path in expected.items():
            with self.subTest(path=relative_path):
                self.assertEqual(path, ROOT / relative_path)
                self.assertTrue(path.is_file())

        self.assertEqual(RUST_ROOT, ROOT / "graphics" / "rust")

    def test_old_sidecar_locations_are_gone(self):
        old_paths = (
            ROOT / "QCOS/sidecars/lisp/lesson_planner.lisp",
            ROOT / "QCOS/sidecars/fortran/projectile.f90",
            ROOT / "QCOS/sidecars/rust/Cargo.toml",
        )
        for path in old_paths:
            with self.subTest(path=path):
                self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
