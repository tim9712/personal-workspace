"""Black-box tests of the maintenance CLI in disposable, independent projects."""

import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / "tools"))
from workspace import runtime_paths

TRACE = Path("skills/trace-runtime/SKILL.md")


def files(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class AgentTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)
        self.root = self.cwd / "framework"
        self.project = self.cwd / "new project"
        self.project.mkdir()
        for relative in runtime_paths(SOURCE, mirrors=True):
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(SOURCE / relative, target)
        self.runtime = files(self.root)
        self.script = self.root / "tools/agent.py"
        self.script.parent.mkdir()
        for source in (SOURCE / "tools").glob("*.py"):
            shutil.copyfile(source, self.script.parent / source.name)

    def cli(self, *args, status=0):
        result = subprocess.run([sys.executable, "-B", self.script, *args],
                                cwd=self.cwd, capture_output=True)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        return result

    def plan(self):
        preview = self.cli("sync").stdout
        match = re.search(rb"Plan SHA256: ([0-9a-f]{64})", preview)
        self.assertIsNotNone(match, preview)
        return match[1].decode()

    def sync(self):
        self.cli("sync", "--apply", "--plan", self.plan())

    def test_review_binds_sources_targets_operations_and_root(self):
        for name in ("alpha", "beta"):
            self.cli("new-project", name, "--apply")
        first = self.root / "projects/alpha/CLAUDE.md"
        second = self.root / "projects/beta/CLAUDE.md"
        source = first.with_name("AGENTS.md")
        first.write_bytes(b"shared note")
        reviewed = self.plan()
        self.assertEqual(reviewed, self.plan())
        for path, content in [(source, b"later policy"), (second, first.read_bytes()),
                              (second, None), (first, source.read_bytes()), (first, None)]:
            with self.subTest(path=path, content=content):
                old = path.read_bytes()
                if content is None:
                    path.unlink()
                else:
                    path.write_bytes(content)
                before = files(self.root)
                self.cli("sync", "--apply", "--plan", reviewed, status=1)
                self.assertEqual(files(self.root), before)
                path.write_bytes(old)
        copy = self.cwd / "other"
        shutil.copytree(self.root, copy)
        before = files(copy)
        result = subprocess.run([sys.executable, "-B", copy / "tools/agent.py", "sync",
                                 "--apply", "--plan", reviewed], capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(files(copy), before)
        self.cli("sync", "--apply", "--plan", reviewed)
        self.assertEqual(first.read_bytes(), source.read_bytes())
        self.assertIn(b"0 changes", self.cli("sync").stdout)
        self.cli("sync", "--apply", "--plan", reviewed, status=1)
        self.cli("sync", "--apply")

    def test_sync_reports_partial_disk_failure_and_can_resume_after_review(self):
        mirror = self.root / "CLAUDE.md"
        mirror.write_bytes(b"pending review")
        skill = self.root / ".claude" / TRACE
        skill.write_bytes(b"other note")
        plan = self.plan()
        before = files(self.root)
        # Exercise the CLI through publication, fail only the second disk replacement.
        probe = """
import os, runpy, sys
from unittest.mock import patch
replace = os.replace
def interrupt(source, target):
    if interrupt.done:
        raise OSError('simulated disk failure')
    replace(source, target)
    interrupt.done = True
interrupt.done = False
sys.argv.pop(0)
sys.path.insert(0, os.path.dirname(sys.argv[0]))
with patch.object(os, 'replace', interrupt):
    runpy.run_path(sys.argv[0], run_name='__main__')
"""
        run = subprocess.run([sys.executable, "-B", "-c", probe, self.script, "sync",
                              "--apply", "--plan", plan], cwd=self.cwd, capture_output=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn(b"simulated disk failure", run.stderr)
        self.assertIn(b"Completed 1", run.stderr)
        self.assertIn(b"pending paths", run.stderr)
        after = files(self.root)
        self.assertEqual(before.keys(), after.keys())
        self.assertEqual(sum(before[k] != after[k] for k in before), 1)
        self.cli("sync", "--apply", "--plan", plan, status=1)
        self.assertEqual(files(self.root), after)
        self.sync()
        self.cli("check")

    def test_check_from_unrelated_directory_and_usage_error(self):
        before = files(self.cwd)
        self.cli("check")
        self.cli("install", status=2)
        self.assertEqual(files(self.cwd), before)

    def test_delegation_is_complete_and_loaded_separately(self):
        delegation = self.cli("context", "engineering", "delegation").stdout
        change = self.cli("context", "engineering", "change").stdout
        self.assertIn(b"## Delegation", delegation)
        self.assertIn(b"### Recovery and cleanup", delegation)
        self.assertNotIn(b"## Change", delegation)
        self.assertIn(b"## Change", change)
        self.assertNotIn(b"## Delegation", change)

    def test_skill_review_and_tool_guidance_are_portable_and_scoped(self):
        excerpt = self.cli("context", "engineering", "tools").stdout
        self.assertIn(b"## Tools", excerpt)
        self.assertNotIn(b"## Change", excerpt)
        self.cli("install", self.project, "--apply")
        self.assertFalse((self.project / "tools").exists())
        for client in (".agents", ".claude"):
            skill = self.project / client / "skills/review-skills/SKILL.md"
            links = re.findall(r"\]\(([^)]+)\)", skill.read_text(encoding="utf-8"))
            for link in links:
                target = (skill.parent / link.partition("#")[0]).resolve(strict=True)
                self.assertTrue(target.is_relative_to(self.project.resolve()))
        self.cli("new-project", "sample", "--apply")
        local = self.root / "projects/sample/.agents/skills/group/audit/SKILL.md"
        local.parent.mkdir(parents=True)
        local.write_bytes(b"---\nname: review-skills\ndescription: Custom.\n---\nLocal.")
        before = files(self.root)
        for command in ("check", "sync"):
            self.assertIn(b"competing skill named review-skills", self.cli(command, status=1).stderr)
        self.assertEqual(files(self.root), before)

    def test_targeted_doctor_and_sections_do_not_traverse_siblings(self):
        for name in ("alpha", "other"):
            self.cli("new-project", name, "--apply")
        scope = self.root / "projects/alpha"
        (scope / "src").mkdir()
        (self.root / "projects/other/CLAUDE.md").write_bytes(b"do not use")
        before = files(self.root)
        output = self.cli("doctor", "projects/alpha/src").stdout
        self.assertIn(b"alpha", output)
        self.assertNotIn(b"other", output)
        root_bytes = len(self.runtime[Path("AGENTS.md")])
        self.cli("doctor", "projects/alpha", "--budget", str(root_bytes + 10), status=1)
        self.cli("doctor", "..", status=1)
        self.cli("context", "../other", "scope", status=1)
        self.cli("context", "knowledge", "missing", status=1)
        self.cli("context", "engineering", "investigation", "--max-bytes", "30", status=1)
        section = self.cli("context", "knowledge", "shared-knowledge").stdout
        self.assertIn(b"Use project knowledge", section)
        self.assertIn(b"## Shared knowledge", section)
        self.assertNotIn(b"## Maintenance", section)
        self.assertEqual(files(self.root), before)
        guide = self.root / ".agents/references/knowledge.md"
        guide.write_bytes(guide.read_bytes() + b"\n## Shared knowledge\n")
        self.cli("context", "knowledge", "shared-knowledge", status=1)

    def test_map_rejects_member_collections_including_windows_aliases(self):
        suffixes = ("", ".", " ") if os.name == "nt" else ("",)
        for group in ("projects", "packages"):
            for member in ("alpha", "beta"):
                folder = self.root / group / member
                folder.mkdir(parents=True)
                (folder / "sample.py").write_bytes(b"def sample(): pass\n")
            output = self.cli("map", f"{group}/alpha", "sample").stdout
            self.assertIn(b"alpha/sample.py", output)
            self.assertNotIn(b"beta", output)
            for suffix in suffixes:
                with self.subTest(group=group, suffix=suffix):
                    result = self.cli("map", group + suffix, "sample", status=1)
                    self.assertNotIn(b"sample.py", result.stdout)

    def test_map_and_doctor_reject_nested_repository_ancestors(self):
        (self.root / ".git").mkdir()
        self.cli("doctor")
        for kind in ("directory", "file"):
            repo = self.root / "vendor" / kind
            src = repo / "src"
            src.mkdir(parents=True)
            (src / "private.py").write_bytes(b"def private(): pass\n")
            marker = repo / ".git"
            if kind == "directory":
                marker.mkdir()
            else:
                marker.write_bytes(b"gitdir: ../metadata\n")
            for command in ("map", "doctor"):
                for scope in (repo, src):
                    with self.subTest(command=command, scope=scope):
                        result = self.cli(command, scope, status=1)
                        self.assertIn(b"repository", result.stderr)
                        self.assertNotIn(b"private", result.stdout)
        self.cli("map", "vendor", status=1)

    def test_knowledge_fingerprints_detect_invalidation_without_edits(self):
        config = self.root / "settings.json"
        config.write_bytes(b'{"carrier":"retail"}')
        note = self.root / "note.md"
        note.write_bytes(self.cli("context", "--fingerprint", config.name).stdout)
        self.cli("context", "--review", note.name)
        config.write_bytes(b'{"carrier":"freight"}')
        before = files(self.root)
        self.assertIn(b"stale evidence", self.cli("context", "--review", note.name, status=1).stderr)
        self.assertEqual(files(self.root), before)
        config.unlink()
        self.cli("context", "--review", note.name, status=1)
        note.write_bytes(b"Evidence " + bytes([96]) + b"../other" + bytes([96]) + b" sha256=" + b"a"*64)
        self.cli("context", "--review", note.name, status=1)

    def test_evidence_rechecks_repository_boundaries_for_notes_and_sources(self):
        (self.root / ".git").mkdir()
        source = Path("packages/common/src/rates.py")
        note = Path("projects/shop/knowledge/rates.md")
        for path in (source, note):
            (self.root / path.parent).mkdir(parents=True)
        (self.root / source).write_bytes(b"rate = 20")
        (self.root / note).write_bytes(self.cli("context", "--fingerprint", source).stdout)
        self.cli("context", "--review", note)

        for member in (Path("packages/common"), Path("projects/shop")):
            marker = self.root / member / ".git"
            for kind in ("file", "directory"):
                if kind == "file":
                    marker.write_bytes(b"gitdir: ../../metadata\n")
                else:
                    marker.mkdir()
                operations = [("--review", note)]
                if member in source.parents:
                    operations.append(("--fingerprint", source))
                for option, path in operations:
                    with self.subTest(member=member, kind=kind, option=option):
                        result = self.cli("context", option, path, status=1)
                        self.assertIn(b"separate repository", result.stderr)
                        self.assertEqual(result.stdout, b"")
                if kind == "file":
                    marker.unlink()
                else:
                    marker.rmdir()
        self.cli("context", "--review", note)

    def test_static_map_combines_imports_and_saved_lsp_without_running_sources(self):
        scope = self.root / "example"
        scope.mkdir()
        (scope / "caller.py").write_bytes(b"from rates import quote\nraise RuntimeError()\n")
        (scope / "rates.py").write_bytes(b"def quote(): pass\n")
        (scope / "notes.md").write_bytes(b"Run quote from caller.\n")
        (scope / "broken.py").write_bytes(b"def incomplete")
        (scope / ".hidden.py").write_bytes(b"def quote(): pass")
        source = scope / "web.ts"
        source.write_bytes(b"export const id = 1")
        lsp = self.cwd / "symbols.json"
        lsp.write_text(json.dumps({"result": [
            {"name": "RateLookup", "location": {"uri": source.as_uri(),
             "range": {"start": {"line": 0, "character": 0}}}},
            {"name": "OutOfScope", "location": {"uri": self.script.as_uri()}},
        ]}), encoding="utf-8")
        before = files(self.root)
        body = self.cli("map", "example", "quote").stdout
        self.assertIn(b"definition quote:1", body)
        self.assertIn(b"-> example/rates.py", body)
        self.assertIn(b"example/notes.md", body)
        self.assertNotIn(b".hidden", body)
        self.assertIn(b"incomplete", body)
        body = self.cli("map", "example", "RateLookup", "--lsp", lsp, "--limit", "1").stdout
        self.assertIn(b"web.ts  lsp RateLookup:1", body)
        self.assertNotIn(b"OutOfScope", body)
        self.cli("map", ".", status=1)
        self.cli("map", "..", status=1)
        self.assertEqual(files(self.root), before)

    def test_stop_hook_is_optional_read_only_and_never_blocks(self):
        def event(**settings):
            return subprocess.run([sys.executable, "-B", self.root / "tools/hook.py"],
                                  input=b'{"hook_event_name":"Stop","message":"private"}',
                                  env=dict(os.environ, WORKSPACE_HOOK_DISABLED=settings.get("disabled", "0")),
                                  capture_output=True, check=True).stdout
        self.assertEqual(event(), b"")
        (self.root / "CLAUDE.md").write_bytes(b"local notes")
        before = files(self.root)
        self.assertIn("systemMessage", json.loads(event()))
        self.assertNotIn(b"private", event())
        self.assertEqual(event(disabled="1"), b"")
        self.assertEqual(files(self.root), before)

    def test_bad_metadata_even_when_copies_match(self):
        original = (self.root / ".agents" / TRACE).read_bytes()
        for field, replacement in ((b"name: trace-runtime", b"name: other"),
                                   (b"name:", b"name: trace-runtime\nname:"),
                                   (b"description:", b"summary:")):
            with self.subTest(replacement=replacement):
                for client in (".agents", ".claude"):
                    (self.root / client / TRACE).write_bytes(original.replace(field, replacement, 1))
                self.cli("check", status=1)

    def test_intents_cannot_be_swapped_and_handoff_requires_content(self):
        body = self.runtime[Path("AGENTS.md")]
        for invalid in (body.replace(b"Runtime dispatch", b"swap")
                        .replace(b"Independent acceptance |", b"Runtime dispatch |")
                        .replace(b"swap,", b"Independent acceptance,"),
                        body.partition(b"## Acceptance handoff")[0] + b"## Acceptance handoff\n"):
            for name in ("AGENTS.md", "CLAUDE.md"):
                (self.root / name).write_bytes(invalid)
            self.cli("check", status=1)

    HANDOFF = (b"Open a new\nsession with a copyable prompt. Include workspace root, revision, "
               b"objective, criteria, design references, entry point, inputs, commands, setup and limits. "
               b"Use verify-change for read-only checks with independent expectations, normal and "
               b"boundary cases. Give evidence for each criterion (passed, failed or unverified) "
               b"and steps to reproduce failures. Omit the author's verdict.\n")

    def test_handoff_checks_required_content_within_its_own_section(self):
        prefix, heading, _ = self.runtime[Path("AGENTS.md")].partition(b"## Acceptance handoff\n")
        body = self.HANDOFF
        stub = b"verify-change read-only unverified\n"
        invalid = {"stub": stub, "other section": stub + b"## Other\n" + body,
                   "comment": stub + b"<!--" + body + b"-->", "duplicate": body + heading + body}
        for phrase in (b"new\nsession", b"copyable", b"entry point", b"independent", b"expectations",
                       b"boundary cases", b"steps to reproduce", b"Omit the author's verdict."):
            invalid[phrase] = body.replace(phrase, b"")
        invalid["unrelated independence"] = body.replace(b"independent ", b"") + b"Independent review.\n"
        invalid["include verdict"] = body.replace(b"Omit", b"Include")
        invalid["unrelated pass"] = b"Even if tests pass. " + body.replace(b"passed, ", b"")
        for reason, content in invalid.items():
            with self.subTest(reason=reason):
                for name in ("AGENTS.md", "CLAUDE.md"):
                    (self.root / name).write_bytes(prefix + heading + content)
                for command in ("check", "sync"):
                    self.assertIn(b"handoff", self.cli(command, status=1).stderr)
        for name in ("AGENTS.md", "CLAUDE.md"):
            (self.root / name).write_bytes(prefix + heading + body)
        self.cli("check")

    def test_handoff_accepts_equivalent_instructions_in_check_and_sync(self):
        prefix, heading, _ = self.runtime[Path("AGENTS.md")].partition(b"## Acceptance handoff\n")
        for original, replacement in (
            (b"independent expectations", b"independently derived expectations"),
            (b"independent expectations", b"independent expected outcomes"),
            (b"independent expectations", b"expected results derived independently"),
            (b"independent expectations", b"expectations, derived independently from the goal"),
            (b"independent expectations", b"expectations (derived independently)"),
            (b"normal and boundary cases", b"checks of normal cases and boundaries"),
            (b"Omit the author's verdict.", b"The implementer's conclusions must be excluded."),
            (b"copyable prompt", b"prompt the user can copy directly"),
        ):
            rewritten = prefix + heading + self.HANDOFF.replace(original, replacement)
            for name in ("AGENTS.md", "CLAUDE.md"):
                (self.root / name).write_bytes(rewritten)
            for command in ("check", "sync"):
                with self.subTest(replacement=replacement, command=command):
                    self.cli(command)

    def test_runtime_sources_and_staging_stop_at_repository_boundaries(self):
        (self.root / ".git").mkdir()
        trial = self.cwd / "trial"
        for folder in (".agents", ".agents/references", ".agents/skills", ".claude",
                       ".claude/skills/verify-change"):
            with self.subTest(folder=folder):
                marker = self.root / folder / ".git"
                marker.write_bytes(b"gitdir: ../metadata\n")
                before = files(self.cwd)
                for args in (("check",), ("sync",), ("install", self.project, "--apply")):
                    self.assertIn(b"repository", self.cli(*args, status=1).stderr)
                if folder in (".agents", ".agents/references"):
                    result = self.cli("context", "engineering", "investigation", status=1)
                    self.assertIn(b"repository", result.stderr)
                    self.assertEqual(result.stdout, b"")
                else:
                    self.assertIn(b"repository", self.cli("doctor", status=1).stderr)
                stage = subprocess.run([sys.executable, "-B", SOURCE / "evals/stage.py", "23",
                                        trial, "--framework", self.root], capture_output=True)
                self.assertEqual(stage.returncode, 2, stage.stderr)
                self.assertIn(b"repository", stage.stderr)
                self.assertFalse(trial.exists())
                self.assertEqual(files(self.cwd), before)
            marker.unlink()
        self.cli("check")

    def test_sync_rechecks_both_repositories_before_any_write(self):
        (self.root / ".git").write_bytes(b"gitdir: ../metadata\n")
        (self.root / ".claude" / TRACE).write_bytes(b"local changes")
        (self.root / "CLAUDE.md").unlink()
        plan = self.plan()
        for folder in (".agents", ".claude", ".claude/skills", ".agents/skills/trace-runtime"):
            with self.subTest(folder=folder):
                marker = self.root / folder / ".git"
                marker.mkdir()
                before = files(self.root)
                result = self.cli("sync", "--apply", "--plan", plan, status=1)
                self.assertIn(b"repository", result.stderr)
                self.assertEqual(files(self.root), before)
            marker.rmdir()
        self.sync()
        self.cli("check")

    def test_install_allows_target_repository_but_no_nested_runtime_repository(self):
        (self.project / ".git").mkdir()
        for folder in (".agents/references", ".claude", ".agents/skills/group/extra"):
            with self.subTest(folder=folder):
                marker = self.project / folder / ".git"
                marker.parent.mkdir(parents=True)
                marker.write_bytes(b"gitdir: ../metadata\n")
                for flags in ([], ["--apply"]):
                    result = self.cli("install", self.project, *flags, status=1)
                    self.assertIn(b"repository", result.stderr)
                    self.assertEqual(files(self.project), {marker.relative_to(self.project): marker.read_bytes()})
            marker.unlink()
        self.cli("install", self.project, "--apply")
        self.assertEqual(files(self.project), self.runtime)

    def test_indexed_skill_resources_roundtrip_without_executing(self):
        entry = self.root / "AGENTS.md"
        entry.write_bytes(entry.read_bytes() + b"\n[More](.agents/references/catalog.md)\n")
        catalog = self.root / ".agents/references/catalog.md"
        catalog.write_bytes(b"[mini](../skills/mini/SKILL.md)\n")
        directory = self.root / ".agents/skills/mini"
        directory.mkdir()
        skill = directory / "SKILL.md"
        skill.write_bytes(b"---\nname: mini\ndescription: Test resources.\n---\nRead examples.\n")
        for resource, data in [("assets/example.json", b"{}"), ("references/demo.md", b"# Demo"),
                               ("scripts/demo.py", b"raise RuntimeError('not for discovery')")]:
            target = directory / resource
            target.parent.mkdir()
            target.write_bytes(data)
            self.cli("sync", status=1)
            skill.write_bytes(skill.read_bytes() + f"[file]({resource})\n".encode())
        self.sync()
        self.cli("check")
        self.cli("install", self.project, "--apply")
        trial = self.cwd / "trial"
        subprocess.run([sys.executable, "-B", SOURCE / "evals/stage.py", "3", trial,
                        "--framework", self.root], check=True, capture_output=True)
        for client in (".agents", ".claude"):
            for root in (self.root, self.project, trial):
                self.assertEqual(files(directory), files(root / client / "skills/mini"))
        catalog.write_bytes(b"[More](catalog.md)\n")
        self.cli("check", status=1)
        catalog.write_bytes(b"[mini](../skills/mini/SKILL.md)\n")
        target.write_bytes(b"new contents")
        result = subprocess.run([sys.executable, "-B", SOURCE / "evals/stage.py", "3", self.cwd / "bad",
                                 "--framework", self.root], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"skill mirror differs", result.stderr)
        self.assertFalse((self.cwd / "bad").exists())
        self.sync()
        self.cli("install", self.project, "--apply", status=1)
        self.assertNotEqual(target.read_bytes(), (self.project / ".agents/skills/mini/scripts/demo.py").read_bytes())

    def test_unmanaged_skill_files_and_redirected_resources_are_protected(self):
        folder = (self.root / ".agents" / TRACE).parent
        for name in ("scripts/file.exe", "assets/.secret", "references/nested/SKILL.md",
                     "scripts/bad.md", "assets/SKILL.md"):
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"private")
            self.cli("sync", status=1)
            shutil.rmtree(folder / name.split("/")[0])
        self.redirect(folder / "assets", self.project)
        self.cli("sync", status=1)

    def test_broken_anchor_and_missing_skill_route_even_when_entry_mirrors_match(self):
        operations = b"[Operations](.agents/references/engineering.md#operations)"
        for path, old, new in (
            ("AGENTS.md", b"#operations", b"#absent"),
            ("AGENTS.md", b"#operations", b"#change"),
            ("AGENTS.md", operations, b"See the guide"),
            ("AGENTS.md", b"Simple lookup", b"Unrelated"),
            ("AGENTS.md", b"## Acceptance handoff", b"## Other"),
            ("AGENTS.md", b"[Workspace](.agents/references/workspace.md)", b"See workspace"),
            ("AGENTS.md", b"workspace.md#improvement", b"workspace.md#scope"),
            ("AGENTS.md", b"trace-runtime/SKILL.md", b"verify-change/SKILL.md"),
            ("AGENTS.md", b"Skill review", b"Unrelated"),
            ("AGENTS.md", b"review-skills/SKILL.md", b"compare-results/SKILL.md"),
        ):
            with self.subTest(old=old):
                original = self.runtime[Path(path)]
                self.assertIn(old, original)
                for name in (path, "CLAUDE.md"):
                    (self.root / name).write_bytes(original.replace(old, new))
                self.cli("check", status=1)
                for name in (path, "CLAUDE.md"):
                    (self.root / name).write_bytes(original)
        (self.root / "README.md").write_bytes(b"[guide](missing.md)")
        self.cli("check", status=1)

    def test_new_skill_needs_route_and_portable_metadata_before_generation(self):
        entry = self.root / "AGENTS.md"
        for name in ("synced", "anthropic-skills", "123", "inspect-input"):
            relative = Path("skills") / name / "SKILL.md"
            source = self.root / ".agents" / relative
            source.parent.mkdir()
            data = f"---\nname: {name}\ndescription: Inspect the input.\n---\nReport its units."
            source.write_bytes(data.encode())
            self.cli("sync", "--apply", status=1)
            link = f"\n[{name}](.agents/{relative.as_posix()})\n"
            entry.write_bytes(self.runtime[Path("AGENTS.md")] + link.encode())
            mirror = self.root / ".claude" / relative
            if name == "inspect-input":
                self.sync()
                self.assertEqual(mirror.read_bytes(), source.read_bytes())
                self.cli("check")
            else:
                self.cli("sync", "--apply", status=1)
                self.assertFalse(mirror.exists())
                source.unlink()
                source.parent.rmdir()
                entry.write_bytes(self.runtime[Path("AGENTS.md")])

    def test_entry_migration_requires_review_and_can_recreate_missing_copy(self):
        mirror = self.root / "CLAUDE.md"
        old = b"@AGENTS.md\n"
        mirror.write_bytes(old)
        before = files(self.cwd)
        self.cli("check", status=1)
        self.cli("sync")
        self.cli("sync", "--apply", status=1)
        self.cli("install", self.project, "--apply", status=1)
        self.assertEqual(files(self.cwd), before)
        self.cli("sync", "--apply", "--replace", hashlib.sha256(old).hexdigest(), status=1)
        self.assertEqual(files(self.cwd), before)
        self.sync()
        self.assertEqual(mirror.read_bytes(), (self.root / "AGENTS.md").read_bytes())
        mirror.unlink()
        self.cli("sync", "--apply", status=1)
        self.assertFalse(mirror.exists())
        self.sync()
        self.cli("check")

    def test_sync_requires_all_current_digests_before_any_write(self):
        mirror = self.root / ".claude/skills"
        notes = self.root / ".claude/notes.txt"
        notes.write_bytes(b"personal")
        expected = files(self.root)
        (mirror / "trace-runtime/SKILL.md").unlink()
        first, second = b"custom comparison", b"custom acceptance"
        (mirror / "compare-results/SKILL.md").write_bytes(first)
        (mirror / "verify-change/SKILL.md").write_bytes(second)
        before = files(self.root)
        self.cli("check", status=1)
        self.cli("sync")
        args = ["sync", "--apply", "--replace", hashlib.sha256(first).hexdigest()]
        self.cli(*args, status=1)
        self.assertEqual(files(self.root), before)
        self.cli(*args, "--replace", hashlib.sha256(second).hexdigest(), status=1)
        self.assertEqual(files(self.root), before)
        self.sync()
        self.assertEqual(files(self.root), expected)
        self.cli("check")

    def test_single_byte_drift_blocks_install_and_unapproved_sync(self):
        target = self.root / ".claude" / TRACE
        target.write_bytes(target.read_bytes() + b" ")
        before = files(self.cwd)
        self.cli("check", status=1)
        self.cli("install", self.project, "--apply", status=1)
        self.cli("sync", "--apply", status=1)
        self.assertEqual(files(self.cwd), before)

    def test_install_preview_exact_runtime_and_idempotence(self):
        (self.root / "README.md").write_bytes(b"maintenance manual")
        notes = self.project / "README.md"
        notes.write_bytes(b"local notes")
        self.cli("install", self.project)
        self.assertEqual(files(self.project), {Path("README.md"): b"local notes"})
        expected = self.runtime | {Path("README.md"): b"local notes"}
        for _ in range(2):
            self.cli("install", self.project, "--apply")
            self.assertEqual(files(self.project), expected)

    def test_unicode_target_with_legacy_output_encoding(self):
        project = self.cwd / "project-\U0001f680"
        project.mkdir()
        subprocess.run([sys.executable, "-B", self.script, "install", project, "--apply"],
                       cwd=self.cwd, env=dict(os.environ, PYTHONIOENCODING="ascii"),
                       capture_output=True, check=True)
        self.assertEqual(files(project), self.runtime)

    def test_install_conflict_stops_whole_batch(self):
        missing = self.cwd / "missing"
        self.cli("install", missing, "--apply", status=1)
        self.assertFalse(missing.exists())
        for path in ("AGENTS.md", "AGENTS.override.md", ".claude/CLAUDE.md",
                     ".claude/skills/verify-change/SKILL.md", ".claude/commands/verify-change.md"):
            with self.subTest(path=path):
                target = self.project / path
                target.parent.mkdir(exist_ok=True, parents=True)
                target.write_bytes(b"local rules")
                self.cli("install", self.project, "--apply", status=1)
                self.assertEqual(files(self.project), {Path(path): b"local rules"})
                target.unlink()

    def redirect(self, link, outside):
        if os.name == "nt":
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                 "$ErrorActionPreference='Stop'; New-Item -ItemType Junction "
                 "-Path $env:LINK_PATH -Target $env:REAL_PATH"],
                env=dict(os.environ, LINK_PATH=str(link), REAL_PATH=str(outside)),
                check=True, capture_output=True,
            )
        else:
            link.symlink_to(outside, target_is_directory=True)

    def test_install_refuses_redirected_parent(self):
        outside = self.cwd / "outside"
        outside.mkdir()
        link = self.project / ".claude"
        self.redirect(link, outside)
        self.cli("install", self.project, "--apply", status=1)
        self.assertEqual(list(outside.iterdir()), [])
        self.assertEqual(list(self.project.iterdir()), [link])

    def test_install_checks_declared_names_and_preserves_unrelated_skills(self):
        for client in (".agents", ".claude"):
            other = self.project / client / "skills/local-helper/SKILL.md"
            other.parent.mkdir(parents=True)
            other.write_bytes(b'---\nname: "trace-runtime" # local\ndescription: Custom\n---\nRun')
            before = files(self.project)
            self.cli("install", self.project, "--apply", status=1)
            self.assertEqual(files(self.project), before)
            other.write_bytes(b'---\nname: local-helper\ndescription: Custom\n---\nRun')
        before = files(self.project)
        self.cli("install", self.project, "--apply")
        self.assertEqual(files(self.project), before | self.runtime)

    def test_nested_and_indented_skill_conflicts_abort_preview_and_apply(self):
        for folder, field in (
            ("group/local", "name: trace-runtime"),
            ("extra", "  name: verify-change"),
            ("another", "name: >-\n  compare-results"),
        ):
            with self.subTest(folder=folder):
                skill = self.project / ".agents/skills" / folder / "SKILL.md"
                skill.parent.mkdir(parents=True)
                pad = "  " if field.startswith("  ") else ""
                skill.write_text(f"---\n{field}\n{pad}description: Local.\n---\nLocal.", encoding="utf-8")
                before = files(self.cwd)
                self.cli("install", self.project, status=1)
                self.cli("install", self.project, "--apply", status=1)
                self.assertEqual(files(self.cwd), before)
                skill.unlink()

    def test_new_project_is_minimal_isolated_and_does_not_merge(self):
        dest = self.root / "projects/parcel-demo"
        args = ("new-project", "parcel-demo")
        self.assertIn(b"3 changes", self.cli(*args).stdout)
        self.assertFalse(dest.parent.exists())
        self.cli(*args, "--apply")
        self.assertEqual({p.name for p in dest.iterdir()}, {"AGENTS.md", "README.md", "CLAUDE.md"})
        self.assertEqual((dest / "CLAUDE.md").read_bytes(), (dest / "AGENTS.md").read_bytes())
        self.assertIn(b"projects/parcel-demo", self.cli("check").stdout)
        self.assertIn(b"0 changes", self.cli("sync").stdout)
        before = files(self.root)
        self.cli(*args, "--apply", status=1)
        self.cli("install", dest, "--apply", status=1)
        self.cli("install", self.project, "--apply")
        self.assertEqual(files(self.root), before)
        self.assertEqual(files(self.project), self.runtime)

    def test_new_project_rejects_escape_reserved_and_preexisting_names(self):
        existing = self.root / "projects/local"
        existing.mkdir(parents=True)
        (existing / "AGENTS.md").write_bytes(b"Local rules")
        (existing / "CLAUDE.md").write_bytes(b"Local rules")
        (existing / "README.md").write_bytes(b"User data")
        before = files(self.cwd)
        for name in ("../escape", "x/y", "x\\y", "con", "lpt1", "local", str(self.cwd)):
            with self.subTest(name=name):
                self.cli("new-project", name, "--apply", status=1)
                self.assertEqual(files(self.cwd), before)

    def test_new_project_rejects_redirected_group(self):
        self.redirect(self.root / "projects", self.project)
        self.cli("new-project", "demo", "--apply", status=1)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_member_mirror_requires_digest_and_preserves_siblings(self):
        for name in ("alpha", "beta"):
            self.cli("new-project", name, "--apply")
        dest = self.root / "projects/alpha"
        entry, mirror = dest / "AGENTS.md", dest / "CLAUDE.md"
        entry.write_bytes(entry.read_bytes() + b"\nLocal rule.\n")
        (self.root / "projects/beta/CLAUDE.md").unlink()
        before = files(self.root)
        self.cli("check", status=1)
        self.cli("sync", "--apply", status=1)
        self.assertEqual(files(self.root), before)
        self.sync()
        self.assertEqual(mirror.read_bytes(), entry.read_bytes())
        self.cli("check")

    def test_install_rejects_aliases_for_a_workspace_descendant(self):
        self.cli("new-project", "alpha", "--apply")
        target = self.root / "projects/alpha/sub"
        target.mkdir()
        aliases = [str(target)]
        if os.name == "nt":
            aliases.append("\\\\?\\" + str(target))
        before = files(self.cwd)
        for path in aliases:
            for flags in ([], ["--apply"]):
                self.cli("install", path, *flags, status=1)
                self.assertEqual(files(self.cwd), before)

    def test_deep_scope_rules_and_skill_checks(self):
        self.cli("new-project", "alpha", "--apply")
        folder = self.root / "projects/alpha/src"
        folder.mkdir()
        (folder / "AGENTS.md").write_bytes(b"Local source instructions.")
        self.cli("check", status=1)
        self.sync()
        self.assertEqual((folder / "CLAUDE.md").read_bytes(), b"Local source instructions.")
        self.cli("check")
        skill = folder / ".agents/skills/group/choice/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_bytes(b"---\nname: trace-runtime\ndescription: Local.\n---\nTest.")
        before = files(self.root)
        self.assertIn(b"competing skill", self.cli("check", status=1).stderr)
        self.cli("sync", "--apply", status=1)
        self.assertEqual(files(self.root), before)

    def test_flow_mapping_skill_needs_review_before_installation(self):
        skill = self.project / ".agents/skills/alternative/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_bytes(b"---\n{name: trace-runtime, description: Local}\n---\nTest.")
        before = files(self.project)
        self.cli("install", self.project, status=1)
        self.cli("install", self.project, "--apply", status=1)
        self.assertEqual(files(self.project), before)

    def test_nested_metadata_and_literal_delimiters_do_not_change_header_scope(self):
        skill = self.project / ".agents/skills/alternative/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_bytes(b"---\nname: local\ndescription: Local\nmetadata:\n  name: trace-runtime\n---\nTest.")
        self.cli("install", self.project)
        skill.write_bytes(b"---\ndescription: |\n  A\n  ---\nname: trace-runtime\n---\nTest.")
        before = files(self.project)
        self.cli("install", self.project, "--apply", status=1)
        self.assertEqual(files(self.project), before)

    def test_workspace_checks_member_policy_and_grouped_skill_names(self):
        self.cli("new-project", "alpha", "--apply")
        dest = self.root / "projects/alpha"
        for path in [".git", "AGENTS.override.md", ".claude/commands/verify-change.md",
                     ".agents/skills/group/local/SKILL.md", ".claude/skills/verify-change/SKILL.md"]:
            with self.subTest(path=path):
                target = dest / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"---\n  name: trace-runtime\n  description: Local.\n---\nLocal.")
                before = files(self.root)
                self.cli("check", status=1)
                self.cli("sync", "--apply", status=1)
                self.assertEqual(files(self.root), before)
                target.unlink()
        self.cli("check")

    def test_shared_knowledge_links_and_external_install_boundary(self):
        directory = self.root / "knowledge/units"
        directory.mkdir(parents=True)
        index = directory.parent / "README.md"
        index.write_bytes(b"[units](units/conversion.md#scale)")
        self.cli("check", status=1)
        note = directory / "conversion.md"
        note.write_bytes(b"# Units\n")
        self.cli("check", status=1)
        note.write_bytes(b"# Scale\n")
        self.cli("check")
        self.cli("install", self.project, "--apply")
        self.assertEqual(files(self.project), self.runtime)

    def test_member_domain_links_validate_real_headings(self):
        self.cli("new-project", "alpha", "--apply")
        member = self.root / "projects/alpha"
        domain = member / "docs/domains/post/router.md"
        domain.parent.mkdir(parents=True)
        (member / "README.md").write_bytes(b"[scope](docs/domains/post/router.md#scope)")
        domain.write_bytes(b"# Scope\n")
        self.cli("check")
        domain.write_bytes(b"# Moved\n")
        self.assertIn(b"missing heading", self.cli("check", status=1).stderr)
        domain.write_bytes(b"# Scope\n[missing](absent.md)\n")
        self.assertIn(b"absent.md", self.cli("check", status=1).stderr)

    def test_package_registration_and_member_links(self):
        package = self.root / "packages/units"
        package.mkdir(parents=True)
        self.cli("check", status=1)
        readme = package / "README.md"
        readme.write_bytes(b"[missing](missing.md)")
        self.cli("check", status=1)
        readme.write_bytes(b"# Units\n")
        self.assertIn(b"packages/units", self.cli("check").stdout)
        (package / "AGENTS.md").write_bytes(b"Units only.\n")
        self.cli("check", status=1)
        self.sync()
        self.cli("check")
