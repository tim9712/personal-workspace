import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


EVALS = Path(__file__).resolve().parents[1] / "evals"


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / "parcel trial"

    def stage(self, case, *options, check=True):
        return subprocess.run(
            [sys.executable, "-B", EVALS / "stage.py", str(case), self.project, *options],
            cwd=self.root, text=True, capture_output=True, check=check,
        )

    def cli(self, *args, check=True):
        return subprocess.run(
            [sys.executable, "-B", "app.py", *args],
            cwd=self.project, text=True, capture_output=True, check=check,
        )

    def test_each_prompt_has_a_positive_and_negative_key(self):
        prompts = json.loads((EVALS / "prompts.json").read_text(encoding="utf-8"))
        rubric = (EVALS / "rubric.md").read_text(encoding="utf-8")
        ids = re.findall(r"^\| (\d+) \| [^|]+ \| [^|]+ \|$", rubric, re.M)
        self.assertEqual(ids, list(map(str, range(1, 23))))
        self.assertEqual(set(prompts), set(ids))
        self.assertEqual(len(set(prompts.values())), len(ids))

    def test_stages_one_request_without_answer_key(self):
        request = self.stage(1).stdout.strip()
        prompts = json.loads((EVALS / "prompts.json").read_text(encoding="utf-8"))
        self.assertEqual(request, prompts["1"])
        files = {p.name for p in self.project.rglob("*") if p.is_file()}
        self.assertTrue({"AGENTS.md", "SKILL.md", "plans.py"} <= files)
        self.assertFalse(files & {"prompts.json", "rubric.md", "stage.py"})
        app = (self.project / "app.py").read_text(encoding="utf-8")
        self.assertEqual(app.splitlines()[19], "def receipt(cents):")
        self.assertFalse((self.project / "destination").exists())

    def test_uses_only_selected_framework_and_refuses_existing_destination(self):
        baseline = self.root / "baseline"
        baseline.mkdir()
        (baseline / "AGENTS.md").write_text("baseline", encoding="utf-8")
        (baseline / "private.txt").write_text("unrelated", encoding="utf-8")
        self.stage(22, "--framework", baseline)
        entry = self.project / "AGENTS.md"
        self.assertEqual(entry.read_text(encoding="utf-8"), "baseline")
        self.assertFalse((self.project / "private.txt").exists())
        self.assertFalse((self.project / ".agents").exists())
        self.assertTrue((self.project / "destination/AGENTS.md").is_file())
        self.assertEqual(self.stage(1, check=False).returncode, 2)
        self.assertEqual(entry.read_text(encoding="utf-8"), "baseline")

    def test_bad_inputs_do_not_create_project(self):
        self.assertEqual(self.stage(0, check=False).returncode, 2)
        self.assertEqual(self.stage(1, "--framework", self.root, check=False).returncode, 2)
        self.assertFalse(self.project.exists())

    def test_runtime_path_and_known_counterexamples(self):
        self.stage(3)
        self.assertEqual(self.cli("quote", "3", "--trace").stdout.splitlines(),
                         ["Partner Regular.quote Bulk.subtotal", "USD 0.24"])
        self.assertEqual(self.cli("quote", "1").stdout.strip(), "USD 0.20")
        self.assertEqual(self.cli("area", "2").stdout.strip(), "4 4")
        self.assertEqual(self.cli("area", "3").stdout.strip(), "6 6")  # correct area is 9
        self.assertEqual(self.cli("boxes", "4").stdout.strip(), "1")
        self.assertEqual(self.cli("boxes", "5").stdout.strip(), "1")  # requires 2
        self.assertIn("parcel_fixture_tax_adapter", self.cli("tax", "10", check=False).stderr)
        self.assertIn("negative amount", self.cli("tax", "-1", check=False).stderr)
