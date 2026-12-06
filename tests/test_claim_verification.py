import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.claim_verification import build_claim_verification
from tools.lesson_request import ROOT, compile_request
from tools.source_evidence import build_source_evidence


SAMPLE = ROOT / "examples" / "lesson_requests" / "feynman-faraday-induction.json"


class ClaimVerificationTests(unittest.TestCase):
    def _records(self, request_path: Path, output_dir: Path):
        compile_request(request_path, output_dir / "lesson.csv")
        manifest = json.loads(
            (output_dir / "lesson.manifest.json").read_text(encoding="utf-8"))
        source_evidence = build_source_evidence(manifest)
        return manifest, source_evidence

    def test_unresolved_source_claims_remain_pending(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            manifest, source_evidence = self._records(
                SAMPLE, Path(temp))

            receipt = build_claim_verification(manifest, source_evidence)

            self.assertEqual(receipt["engine_status"], "integrated_pending_only")
            self.assertEqual(receipt["claim_count"], len(manifest["segments"]))
            self.assertEqual(receipt["pending_count"], receipt["claim_count"])
            self.assertEqual(
                {claim["verdict"] for claim in receipt["claims"]}, {"PENDING"})
            first = receipt["claims"][0]
            self.assertEqual(first["claim_text_status"], "unparsed_narration")
            self.assertIn("source_page_unresolved", first["reasons"])
            self.assertIn("derivation_witness_unreviewed", first["reasons"])
            self.assertIsNone(first["attestation"])
            self.assertRegex(receipt["receipt_sha256"], r"^[0-9a-f]{64}$")
            recorded_digest = receipt.pop("receipt_sha256")
            encoded = json.dumps(
                receipt, ensure_ascii=False, allow_nan=False, sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
            self.assertEqual(hashlib.sha256(encoded).hexdigest(),
                             recorded_digest)

    def test_attached_pages_do_not_promote_claims(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            root = Path(temp)
            source_path = root / "source.txt"
            source_path.write_text("A page with source material.\n",
                                  encoding="utf-8")
            request = json.loads(SAMPLE.read_text(encoding="utf-8"))
            request["sources"][0]["path"] = source_path.relative_to(
                ROOT).as_posix()
            request["sources"][0]["page_selection"] = "1"
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request), encoding="utf-8")
            manifest, source_evidence = self._records(request_path, root)

            receipt = build_claim_verification(manifest, source_evidence)

            self.assertTrue(all(
                claim["verdict"] == "PENDING"
                for claim in receipt["claims"]))
            self.assertIn(
                "page_to_claim_mapping_unreviewed",
                receipt["claims"][0]["reasons"])
            self.assertTrue(receipt["claims"][0]["evidence"][0]["page_numbers"])

    def test_rejects_source_evidence_from_another_request(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            manifest, source_evidence = self._records(SAMPLE, Path(temp))
            source_evidence["request_sha256"] = "0" * 64

            with self.assertRaisesRegex(ValueError, "identities do not match"):
                build_claim_verification(manifest, source_evidence)


if __name__ == "__main__":
    unittest.main()
