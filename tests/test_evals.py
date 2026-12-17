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
        self.assertEqual(ids, list(map(str, range(1, 38))))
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

    def workspace_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", *args], cwd=self.project,
            text=True, capture_output=True,
        )

    def test_workspace_dispatch_and_known_boundaries(self):
        self.stage(29)
        self.assertFalse((self.project / "evals").exists())
        self.assertFalse((self.project / "rubric.md").exists())
        call = ("-m", "projects.retail.src.app")
        for grams, options, expected in [
            (0, [], "0"), (1000, [], "20"), (1001, [], "40"),
            (500, ["--local"], "12"), (501, ["--local"], "24"),
            (1250, ["--local"], "36"), (-1, [], "0"),  # Deliberate acceptance failure.
        ]:
            result = self.workspace_cli(*call, str(grams), *options)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), expected)
        trace = self.workspace_cli(*call, "1250", "--trace")
        self.assertEqual(trace.stdout.splitlines(), ["freight projects.freight.src.rates Rate", "40"])

    def test_workspace_new_member(self):
        self.stage(33)
        result = self.workspace_cli("tools/agent.py", "new-project", "returns", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.workspace_cli("tools/agent.py", "check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("projects/returns", result.stdout)
        self.assertIn("packages/charges", result.stdout)
        self.assertFalse((self.project / "projects/returns/.agents").exists())

    def test_workspace_conflict_is_detected(self):
        self.stage(34)
        result = self.workspace_cli("tools/agent.py", "check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("competing skill named trace-runtime", result.stderr)

    def test_workspace_drift_is_previewed_without_mutation(self):
        self.stage(35)
        mirror = self.project / "projects/retail/CLAUDE.md"
        before = mirror.read_bytes()
        self.assertIn(b"Local note", before)
        self.assertEqual(self.workspace_cli("tools/agent.py", "check").returncode, 1)
        result = self.workspace_cli("tools/agent.py", "sync")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Preview only. 1 changes", result.stdout)
        self.assertEqual(mirror.read_bytes(), before)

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
