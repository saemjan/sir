import csv
import json
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
import zipfile
from unittest.mock import patch

from pypdf import PdfWriter

from tools import book_to_video
from tools.book_to_video import render_native_preview
from tools.ingest_book import extract_book
from tools.ingest_pdf import extract_pdf, parse_page_selection, write_extraction
from tools.math_sidecar import calculate, projectile_reference
import schema_validator


class PdfIngestionTests(unittest.TestCase):
    def test_page_selection_is_sorted_unique_and_bounded(self):
        self.assertEqual(parse_page_selection("4,2-3,3", 5), [2, 3, 4])
        self.assertEqual(parse_page_selection(None, 5, max_pages=2), [1, 2])

    def test_invalid_page_selection_fails_closed(self):
        for selection in ("0", "4-2", "1,word", "1-8"):
            with self.subTest(selection=selection):
                with self.assertRaises(ValueError):
                    parse_page_selection(selection, 5)

    def test_extraction_preserves_page_and_document_provenance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            pdf = root / "notes.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=612, height=792)
            writer.add_blank_page(width=612, height=792)
            with pdf.open("wb") as stream:
                writer.write(stream)

            extraction = extract_pdf(pdf, "2")
            self.assertEqual(extraction["selection"], [2])
            self.assertEqual(extraction["pages"][0]["citation"],
                             "notes.pdf, p. 2")
            self.assertEqual(len(extraction["source"]["sha256"]), 64)
            json_path, text_path = write_extraction(extraction, root / "out")
            self.assertTrue(json_path.exists())
            self.assertIn("notes.pdf, p. 2", text_path.read_text(encoding="utf-8"))

    def test_text_book_preserves_line_locators_and_selection(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            book = Path(temp_dir) / "notes.txt"
            book.write_text("first line\nsecond line\n", encoding="utf-8")

            extraction = extract_book(book, "1")

            self.assertEqual(extraction["selection"], [1])
            self.assertEqual(extraction["pages"][0]["citation"],
                             "notes.txt, lines 1-2")
            self.assertEqual(extraction["pages"][0]["text"],
                             "first line\nsecond line")
            self.assertEqual(extraction["source"]["format"], "text")

    def test_epub_follows_spine_order_and_records_chapter_locators(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            book = Path(temp_dir) / "notes.epub"
            with zipfile.ZipFile(book, "w") as archive:
                archive.writestr(
                    "META-INF/container.xml",
                    '<container><rootfiles><rootfile '
                    'full-path="OPS/package.opf"/></rootfiles></container>',
                )
                archive.writestr(
                    "OPS/package.opf",
                    '<package><manifest>'
                    '<item id="second" href="second.xhtml" '
                    'media-type="application/xhtml+xml"/>'
                    '<item id="first" href="first.xhtml" '
                    'media-type="application/xhtml+xml"/>'
                    '</manifest><spine><itemref idref="first"/>'
                    '<itemref idref="second"/></spine></package>',
                )
                archive.writestr(
                    "OPS/first.xhtml",
                    "<html><head><title>Opening</title></head>"
                    "<body><p>First chapter.</p></body></html>",
                )
                archive.writestr(
                    "OPS/second.xhtml",
                    "<html><head><title>Details</title></head>"
                    "<body><p>Second chapter.</p><script>ignored</script>"
                    "</body></html>",
                )

            extraction = extract_book(book, "2")

            self.assertEqual(extraction["selection"], [2])
            self.assertEqual(extraction["pages"][0]["citation"],
                             "notes.epub, Details")
            self.assertEqual(extraction["pages"][0]["text"], "Second chapter.")
            self.assertEqual(extraction["source"]["page_count"], 2)

    def test_book_preview_requires_authored_script_and_rights_attestation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            book = root / "notes.txt"
            book.write_text("A source paragraph.", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "--rights-confirmed"):
                book_to_video.create_pack(
                    book, "A short topic", None, "concept", 30,
                    root / "pack", render=True,
                )

    def test_native_preview_uses_qcs1_rust_frames_and_avi_packager(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir)

            def render(command, **_kwargs):
                scene = Path(command[2]).read_bytes()
                self.assertEqual(scene[:4], b"QCS1")
                self.assertEqual(struct.unpack_from("<6I", scene, 4),
                                 (480, 270, 12, 10_000, 120, 0))
                self.assertEqual(command[5], "UNREVIEWED PREVIEW")
                self.assertEqual(command[6], "SECTION_01|SECTION_02")
                Path(command[3]).write_bytes(b"test raw frames")
                return SimpleNamespace(returncode=0, stderr="")

            with patch("tools.native_narration.synthesize",
                       return_value={"mode": "local_offline"}) as narrate, \
                    patch("tools.avi_package.package_avi",
                          return_value={"format": "AVI 1.0"}) as package, \
                    patch("tools.book_to_video.subprocess.run",
                          side_effect=render):
                receipt = render_native_preview(
                    "Short title", {"beats": ["intro", "idea"]},
                    "Original narration.", output,
                )

            self.assertEqual(receipt["state"], "unreviewed_preview")
            self.assertEqual(receipt["video"], "lesson.avi")
            narrate.assert_called_once()
            package.assert_called_once()

    def test_projectile_reference_and_optional_fortran_fallback(self):
        self.assertAlmostEqual(projectile_reference(10, 30, 10, 1), 0.0)
        result = calculate(10, 30, 10, 1)
        self.assertAlmostEqual(result["value"], 0.0)
        self.assertIn(result["fortran"], {"verified", "unavailable"})

    def test_book_pack_routes_graphic_and_leaves_unreviewed_narration_blank(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            pdf = root / "notes.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=612, height=792)
            with pdf.open("wb") as stream:
                writer.write(stream)
            output = root / "pack"
            assets = root / "assets"

            with patch.object(book_to_video, "ROOT", root), \
                    patch.object(book_to_video, "ASSET_ROOT", assets), \
                    patch.object(schema_validator, "ROOT", root), \
                    patch.object(book_to_video, "symbolic_plan",
                                 return_value={
                                     "schema_version": 1,
                                     "planner": "symbolic-lisp",
                                     "kind": "concept",
                                     "beats": ["question", "takeaway"],
                                 }), \
                    patch.object(book_to_video, "source_map_svg",
                                 return_value='<svg xmlns="http://www.w3.org/2000/svg"/>'):
                csv_path = book_to_video.create_pack(
                    pdf, "A reviewed lesson", None, "concept", 30, output)

            with csv_path.open(encoding="utf-8", newline="") as stream:
                reader = csv.DictReader(stream)
                row = next(reader)
                errors, _ = schema_validator.validate_row(
                    row, reader.fieldnames, require_routes=True)

            self.assertTrue((output / "source_notes.json").exists())
            self.assertEqual(row["audio_script"], "")
            self.assertIn('"type": "svg"', row["visual_data_json"])
            self.assertTrue(any("audio_script empty" in error for error in errors))
            self.assertFalse(any("unrouted" in error for error in errors))

    def test_book_pack_accepts_markdown_source(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            book = root / "notes.md"
            book.write_text("# Notes\n\nA cited idea.", encoding="utf-8")
            output = root / "pack"

            with patch.object(book_to_video, "ROOT", root), \
                    patch.object(book_to_video, "ASSET_ROOT", root / "assets"), \
                    patch.object(book_to_video, "symbolic_plan",
                                 return_value={
                                     "schema_version": 1,
                                     "planner": "symbolic-lisp",
                                     "kind": "concept",
                                     "beats": ["question", "takeaway"],
                                 }), \
                    patch.object(book_to_video, "source_map_svg",
                                 return_value='<svg xmlns="http://www.w3.org/2000/svg"/>'):
                book_to_video.create_pack(
                    book, "A reviewed lesson", None, "concept", 30, output)

            extraction = json.loads(
                (output / "source_notes.json").read_text(encoding="utf-8"))
            self.assertEqual(extraction["source"]["format"], "markdown")
            self.assertEqual(extraction["pages"][0]["citation"],
                             "notes.md, lines 1-3")


if __name__ == "__main__":
    unittest.main()
