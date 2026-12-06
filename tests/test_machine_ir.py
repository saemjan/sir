import ctypes
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.engine_paths import RUST_MANIFEST

ROOT = Path(__file__).resolve().parents[1]
HEADER = struct.Struct("<4sII")
INSTRUCTION = struct.Struct("<IIIIi")

CONST_I32 = 1
ADD_I32 = 2
RETURN_I32 = 6
OK = 0
INVALID = 1
VERSION_UNSUPPORTED = 4
OVERFLOW = 5


def encode_program(instructions, version=1):
    return HEADER.pack(b"QMIR", version, len(instructions)) + b"".join(
        INSTRUCTION.pack(*instruction) for instruction in instructions
    )


class MachineIRWireTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compiler = (shutil.which("cc") or shutil.which("gcc") or
                    shutil.which("clang"))
        if not compiler:
            raise unittest.SkipTest("a C compiler is required for Machine IR FFI tests")
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="qcos-mir-ffi-")
        cls.library_path = Path(cls.temp_dir.name) / "libqcos_machine_ir.so"
        subprocess.run(
            [compiler, "-std=c17", "-Wall", "-Wextra", "-Werror", "-pedantic",
             "-fPIC", "-shared", str(ROOT / "core/c17/machine_ir.c"),
             "-o", str(cls.library_path)],
            check=True, capture_output=True, text=True,
        )
        cls.library = ctypes.CDLL(str(cls.library_path))
        cls.library.qcos_mir_execute_wire.argtypes = [
            ctypes.POINTER(ctypes.c_uint8),
            ctypes.c_uint32,
            ctypes.POINTER(ctypes.c_int32),
        ]
        cls.library.qcos_mir_execute_wire.restype = ctypes.c_int
        cls.rust_emitted_wire = subprocess.run(
            [
                shutil.which("cargo") or "cargo",
                "run",
                "--quiet",
                "--manifest-path",
                str(RUST_MANIFEST),
                "--example",
                "machine_ir_emit",
            ],
            check=True,
            capture_output=True,
        ).stdout

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "temp_dir"):
            cls.temp_dir.cleanup()

    def execute(self, wire, initial_result=0):
        input_buffer = (ctypes.c_uint8 * len(wire)).from_buffer_copy(wire)
        result = ctypes.c_int32(initial_result)
        status = self.library.qcos_mir_execute_wire(
            input_buffer, len(wire), ctypes.byref(result),
        )
        return status, result.value

    def test_python_encoded_wire_executes_in_c17(self):
        wire = encode_program([
            (CONST_I32, 0, 0, 0, 40),
            (CONST_I32, 1, 0, 0, 2),
            (ADD_I32, 2, 0, 1, 0),
            (RETURN_I32, 0, 2, 0, 0),
        ])
        self.assertEqual(self.execute(wire), (OK, 42))

    def test_rust_frontend_wire_executes_in_c17(self):
        self.assertEqual(self.execute(self.rust_emitted_wire), (OK, 42))

    def test_signed_wire_immediate_is_preserved(self):
        wire = encode_program([
            (CONST_I32, 0, 0, 0, -1),
            (RETURN_I32, 0, 0, 0, 0),
        ])
        self.assertEqual(self.execute(wire), (OK, -1))

    def test_version_and_length_errors_leave_result_unchanged(self):
        wire = encode_program([
            (CONST_I32, 0, 0, 0, 1),
            (RETURN_I32, 0, 0, 0, 0),
        ])
        status, result = self.execute(encode_program([], version=2), 77)
        self.assertEqual((status, result), (VERSION_UNSUPPORTED, 77))
        status, result = self.execute(wire + b"\x00", 77)
        self.assertEqual((status, result), (INVALID, 77))

    def test_signed_overflow_is_explicit_and_does_not_write_result(self):
        wire = encode_program([
            (CONST_I32, 0, 0, 0, 2**31 - 1),
            (CONST_I32, 1, 0, 0, 1),
            (ADD_I32, 2, 0, 1, 0),
            (RETURN_I32, 0, 2, 0, 0),
        ])
        status, result = self.execute(wire, 77)
        self.assertEqual((status, result), (OVERFLOW, 77))


if __name__ == "__main__":
    unittest.main()
