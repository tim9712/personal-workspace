"""Black-box tests of the maintenance CLI in disposable, independent projects."""

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1]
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
        for pattern in ("AGENTS.md", "CLAUDE.md", ".agents/references/*.md",
                        ".agents/skills/*/SKILL.md", ".claude/skills/*/SKILL.md"):
            for source in SOURCE.glob(pattern):
                target = self.root / source.relative_to(SOURCE)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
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

    def test_check_from_unrelated_directory_and_usage_error(self):
        before = files(self.cwd)
        self.cli("check")
        self.cli("install", status=2)
        self.assertEqual(files(self.cwd), before)

    def test_bad_metadata_even_when_copies_match(self):
        original = (self.root / ".agents" / TRACE).read_bytes()
        for field, replacement in ((b"name: trace-runtime", b"name: other"),
                                   (b"name:", b"name: trace-runtime\nname:"),
                                   (b"description:", b"summary:")):
            with self.subTest(replacement=replacement):
                for client in (".agents", ".claude"):
                    (self.root / client / TRACE).write_bytes(original.replace(field, replacement, 1))
                self.cli("check", status=1)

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
                old = hashlib.sha256(self.runtime[Path("CLAUDE.md")]).hexdigest()
                self.cli("sync", "--apply", "--replace", old)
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
        self.cli("sync", "--apply", "--replace", hashlib.sha256(old).hexdigest())
        self.assertEqual(mirror.read_bytes(), (self.root / "AGENTS.md").read_bytes())
        mirror.unlink()
        self.cli("sync", "--apply")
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
        self.cli(*args, "--replace", hashlib.sha256(second).hexdigest())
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
        old = hashlib.sha256(mirror.read_bytes()).hexdigest()
        entry.write_bytes(entry.read_bytes() + b"\nLocal rule.\n")
        (self.root / "projects/beta/CLAUDE.md").unlink()
        before = files(self.root)
        self.cli("check", status=1)
        self.cli("sync", "--apply", status=1)
        self.assertEqual(files(self.root), before)
        self.cli("sync", "--apply", "--replace", old)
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
        self.cli("sync", "--apply")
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
        self.cli("sync", "--apply")
        self.cli("check")
