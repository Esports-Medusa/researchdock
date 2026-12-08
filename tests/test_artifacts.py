"""Focused M2 artifact-boundary tests; no Docker or full-suite rerun."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("artifact_validation", ROOT / "tasks/statistics/validate_output.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=ROOT / ".local")
        self.addCleanup(self.temporary.cleanup)
        self.output = Path(self.temporary.name)
        self.row = {"group": "gamma", "count": 1, "mean": 7.0, "min": 7.0, "max": 7.0}
        self.write()

    def write(self):
        (self.output / "summary.json").write_text(json.dumps({"groups": [self.row]}))
        (self.output / "summary.csv").write_text("group,count,mean,min,max\ngamma,1,7.0,7.0,7.0\n")
        self.sign()

    def sign(self):
        (self.output / "_SUCCESS.json").write_text(json.dumps({"schema_version": 1, "sha256": {
            name: hashlib.sha256((self.output / name).read_bytes()).hexdigest()
            for name in ("summary.json", "summary.csv")}}))

    def test_arbitrary_group_is_accepted_without_mutation(self):
        before = {p.name: p.read_bytes() for p in self.output.iterdir()}
        self.assertEqual(set(module.validate_output(self.output, 0)), {"summary.json", "summary.csv"})
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.output.iterdir()})

    def test_failed_or_unknown_exit_rejected(self):
        for code in (1, 2, 137, None, False):
            with self.subTest(code=code), self.assertRaises(ValueError):
                module.validate_output(self.output, code)

    def test_missing_marker_and_residual_file_rejected(self):
        (self.output / "_SUCCESS.json").unlink()
        with self.assertRaises(ValueError):
            module.validate_output(self.output, 0)
        self.sign()
        (self.output / ".pending").write_text("partial")
        with self.assertRaises(ValueError):
            module.validate_output(self.output, 0)

    def test_tampered_bytes_rejected(self):
        (self.output / "summary.csv").write_text("corrupted")
        with self.assertRaises(ValueError):
            module.validate_output(self.output, 0)

    def test_matching_hashes_do_not_bypass_schema(self):
        self.row["count"] = True
        self.write()
        with self.assertRaises(ValueError):
            module.validate_output(self.output, 0)

    def test_matching_hashes_do_not_bypass_cross_format_check(self):
        (self.output / "summary.csv").write_text("group,count,mean,min,max\ngamma,1,8.0,7.0,7.0\n")
        self.sign()
        with self.assertRaises(ValueError):
            module.validate_output(self.output, 0)

    def test_symlink_rejected(self):
        (self.output / "summary.csv").unlink()
        (self.output / "summary.csv").symlink_to(self.output / "summary.json")
        with self.assertRaises(ValueError):
            module.validate_output(self.output, 0)


if __name__ == "__main__":
    unittest.main()
