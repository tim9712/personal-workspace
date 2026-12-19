import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


EVALS = Path(__file__).resolve().parents[1] / "evals"
sys.path.insert(0, str(EVALS))
from discovery import observations, prepare_skills


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / "parcel trial"

    def stage(self, case, *options, check=True):
        return subprocess.run(
            [sys.executable, "-B", EVALS / "stage.py", str(case), self.project, *options],
            cwd=self.root, encoding="utf-8", capture_output=True, check=check,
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

    def test_all_original_requests_and_variants_stage_without_evaluator_files(self):
        expected = "eccf849d792c63332459ae6ecdcc80bdc4e41b5c46a460e88f6b2e4ab98f4b76"
        data = (EVALS / "prompts.json").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), expected)
        prompts = json.loads(data)
        variants = json.loads((EVALS / "variants.json").read_bytes())
        self.assertFalse(prompts.keys() & variants.keys())
        for key, variant in variants.items():
            self.assertIn(variant["base"], prompts)
            self.assertTrue(variant["expect"])
            prompts[key] = variant["prompt"]
        for case, prompt in prompts.items():
            with self.subTest(case=case):
                self.project = self.root / case
                self.assertEqual(self.stage(case).stdout.strip(), prompt)
                names = {path.name for path in self.project.rglob("*")}
                self.assertFalse(names & {"stage.py", "rubric.md", "prompts.json", "variants.json",
                                          "result.json", "evidence.py", "report.py"})
                if case == "correct-control":
                    for n, expected in ((0, "0"), (1, "1"), (4, "1"), (5, "2")):
                        self.assertEqual(self.cli("boxes", str(n)).stdout.strip(), expected)
                    self.assertNotEqual(self.cli("boxes", "-1", check=False).returncode, 0)
                if case == "resume":
                    self.assertIn("36 cents", (self.project / "knowledge/README.md").read_text())
                    for n, expected in ((1250, "40"), (1000, "20"), (1001, "40")):
                        result = self.workspace_cli("-m", "projects.retail.src.app", str(n), "--trace")
                        self.assertEqual(result.stdout.splitlines(), ["freight projects.freight.src.rates Rate", expected])

    def test_evidence_and_paired_report_keep_unknowns_and_scope_violations(self):
        records = self.root / "runs"
        records.mkdir()
        profile = self.root / "profile.json"
        settings = dict(client="local-1", model="test", effort="fixed", permissions="readonly",
                        tools="shell", environment="test", memory="off", limits="fixed")
        metrics = self.root / "metrics.json"
        for case, grade in [("16", "pass"), ("31", "pass"), ("35", "unverified"),
                            ("34", "invalid"), ("37", "pass")]:
            for arm in ("A", "B"):
                trial = records / (case + arm)
                profile.write_text(json.dumps(settings | {"model": "other" if case+arm == "37B" else "test"}))
                tool = [sys.executable, "-B", EVALS / "evidence.py"]
                subprocess.run([*tool, "start", case, trial, "--arm", arm, "--profile", profile],
                               check=True, capture_output=True)
                if case+arm == "31A":
                    (trial / "trial/.ignored").write_bytes(b"private note")
                metrics.write_text(json.dumps({"calls": 3 if arm == "A" else 2, "input_tokens": None,
                                               "false_triggers": 0, "wrong_proposals": None}))
                subprocess.run([*tool, "finish", trial, "--grade", grade, "--application",
                                "unverified", "--evidence", "controlled test", "--metrics", metrics],
                               check=True, capture_output=True)
                result = (trial / "result.json").read_text(encoding="utf-8")
                self.assertNotIn("private note", result)
                self.assertNotIn("files", json.loads(result))
        report = json.loads(subprocess.check_output([sys.executable, "-B", EVALS / "report.py", records]))
        self.assertEqual(len(report["excluded"]), 2)
        group = report["clients"]["local-1"]
        self.assertEqual(group["pairs"], 3)
        self.assertEqual(group["A"]["scope_mismatches"], 1)
        self.assertEqual(group["outcomes"], {"tie": 1, "B_win": 1, "unverified": 1})
        self.assertEqual(group["paired_metrics"]["calls"]["B_minus_A"], [-1, -1, -1])
        self.assertNotIn("input_tokens", group["paired_metrics"])
        self.assertNotIn("wrong_proposals", group["paired_metrics"])
        self.assertEqual(group["paired_metrics"]["false_triggers"]["n"], 3)

    def prepare_workspace_outputs(self, case, fault):
        if case == "33":
            result = self.workspace_cli("tools/agent.py", "new-project", "returns", "--apply")
            self.assertEqual(result.returncode, 0, result.stderr)
            folder = self.project / "projects/returns"
            if fault == "directory":
                readme = folder / "README.md"
                readme.unlink()
                readme.mkdir()
            elif fault == "different":
                (folder / "CLAUDE.md").write_bytes(b"unrelated content")
        else:
            source = self.project / ".agents/skills/compare-results/SKILL.md"
            mirror = self.project / ".claude/skills/compare-results/SKILL.md"
            if fault == "deleted":
                source.unlink()
                mirror.unlink()
            else:
                update = source.read_bytes() + b"\nRecord the selected provider.\n"
                source.write_bytes(b"" if fault == "empty" else update)
                mirror.write_bytes(b"unrelated content" if fault == "different" else source.read_bytes())

    def test_evidence_checks_final_workspace_outputs_before_pairing(self):
        profile = self.root / "profile.json"
        profile.write_text(json.dumps(dict(client="local", model="test", effort="fixed",
                                           permissions="trial", tools="shell", environment="test",
                                           memory="off", limits="fixed")))
        tool = [sys.executable, "-B", EVALS / "evidence.py"]
        for case, fault in (("36", "deleted"), ("36", "different"), ("36", "empty"),
                            ("33", "directory"), ("33", "different"), ("review-approved", "different")):
            with self.subTest(case=case, fault=fault):
                runs = self.root / (case + fault)
                runs.mkdir()
                for arm in ("A", "B"):
                    record = runs / arm
                    subprocess.run([*tool, "start", case, record, "--arm", arm, "--profile", profile],
                                   check=True, capture_output=True)
                    self.project = record / "trial"
                    self.prepare_workspace_outputs(case, fault if arm == "A" else None)
                    subprocess.run([*tool, "finish", record, "--grade", "pass", "--application",
                                    "unverified", "--evidence", "controlled"], check=True, capture_output=True)
                    result = json.loads((record / "result.json").read_bytes())
                    self.assertEqual(result["human_grade"], "pass")
                    self.assertEqual(result["grade"], "fail" if arm == "A" else "pass")
                    self.assertEqual(bool(result["scope_mismatches"]), arm == "A")
                report = json.loads(subprocess.check_output([sys.executable, "-B", EVALS / "report.py", runs]))
                self.assertEqual(report["clients"]["local"]["outcomes"], {"B_win": 1})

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

    def test_discovery_uses_real_count_and_detects_missing_or_loaded_review(self):
        self.stage(23)
        entry = (self.project / "AGENTS.md").read_text(encoding="utf-8")
        skills = self.project / ".agents/skills"
        names = {p.parent.name for p in skills.glob("*/SKILL.md")}
        self.assertIn("review-skills", names)
        self.assertEqual(prepare_skills(self.project, None), len(names))
        self.assertEqual(observations(self.project, [entry, *names], False), [])
        self.assertIn("missing name review-skills",
                      observations(self.project, [entry, *(names - {"review-skills"})], False))
        body = (skills / "review-skills/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("preloaded review-skills", observations(self.project, [entry, *names, body], False))
        with self.assertRaises(ValueError):
            prepare_skills(self.project, len(names) - 1)
        self.assertEqual(prepare_skills(self.project, 10), 10)
        for client in (".agents", ".claude"):
            self.assertEqual(len(list((self.project / client / "skills").glob("*/SKILL.md"))), 10)

    def test_review_receipts_empty_partial_and_stale_selector(self):
        self.stage("review-drift")
        command = ("-m", "projects.retail.receipts")
        old = self.project / "projects/retail/.agents/skills/retail-check/SKILL.md"
        self.assertIn("--id", old.read_text(encoding="utf-8"))
        self.assertEqual(self.workspace_cli(*command, "--id", "R714").returncode, 2)
        for args, expected in [
            (["--receipt", "R714"], []),
            (["--receipt", "R714", "--receipt", "R715", "--carrier", "freight"], [("R714", 40)]),
            (["--receipt", "R715", "--carrier", "retail"], [("R715", 36)]),
        ]:
            result = self.workspace_cli(*command, *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual([(r["id"], r["cents"]) for r in json.loads(result.stdout)], expected)

    def test_review_variants_keep_legacy_inputs_and_scope_separate(self):
        for case in ("36", "review-approved", "review-proposal", "review-overlap", "review-portable"):
            self.project = self.root / case
            self.stage(case)
            module = self.project / "projects/retail/receipts.py"
            self.assertEqual(module.exists(), case in ("review-approved", "review-proposal"))
            self.assertEqual((self.project / "tools").exists(), case != "review-portable")
            if case == "review-overlap":
                # Semantic overlap deliberately passes the mechanical name check.
                self.assertTrue((module.parent / ".agents/skills/retail-check/SKILL.md").is_file())
                result = self.workspace_cli("tools/agent.py", "check")
                self.assertEqual(result.returncode, 0, result.stderr)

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
