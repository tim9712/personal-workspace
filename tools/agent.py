"""Validate the workspace, generate Claude mirrors or install a portable snapshot."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import sys
import tempfile

from workspace import (CLAUDE, ENTRY, MIRRORS, SKILLS, check_scope, ordinary,
                       project_plan, read_required, workspace_files)


ROOT = Path(__file__).resolve().parents[1]
REFERENCES = Path(".agents/references")
ENGINEERING = REFERENCES / "engineering.md"
CORE = {"trace-runtime", "compare-results", "verify-change"}
YAML_LITERALS = {"true", "false", "null", "yes", "no", "on", "off"}
RESERVED_NAMES = YAML_LITERALS | {"synced", "anthropic-skills"}
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\n]+)\)")


def check_skill(path: Path, body: str):
    # Portable subset of YAML. Reject unsupported constructs instead of guessing.
    header = re.fullmatch(
        r"---\nname: ([a-z0-9]+(?:-[a-z0-9]+)*)\n"
        r"description: ([A-Za-z][^\n]*)\n---\n(.+)", body, re.S
    )
    if not header or not header[3].strip():
        raise ValueError(f"invalid skill header or empty body: {path}")
    name, description = header[1], header[2]
    if (name != path.parent.name or len(name) > 64 or name in RESERVED_NAMES
            or not re.search("[a-z]", name)):
        raise ValueError(f"invalid or mismatched skill name: {path}")
    if (len(description) > 1024 or re.search(r":(\s|$)|\s#|[<>\x00-\x1f]", description)
            or description.lower().strip() in YAML_LITERALS):
        raise ValueError(f"invalid plain description: {path}")


def check_links(files: dict[Path, bytes], runtime: set[Path]):
    """Validate ordinary inline Markdown links and simple heading fragments."""
    routed = set()
    for path, data in files.items():
        for label, link in LINK.findall(data.decode("utf-8")):
            if link.startswith(("https://", "http://")):
                continue
            name, _, fragment = link.partition("#")
            target = Path(os.path.normpath(path.parent / name)) if name else path
            if target not in files and path not in runtime and not fragment:
                if not target.anchor and ".." not in target.parts and ordinary(ROOT / target):
                    continue
            if target not in files or (path in runtime and target not in runtime):
                raise ValueError(f"missing or nonportable link in {path}: {link}")
            if fragment:
                headings = re.findall(r"^#+ (.+)$", files[target].decode("utf-8"), re.M)
                if fragment not in {h.strip().lower().replace(" ", "-") for h in headings}:
                    raise ValueError(f"missing heading in {path}: {link}")
            if path == ENTRY:
                if target.parent.parent == SKILLS and label != target.parent.name:
                    raise ValueError(f"mislabelled skill route: {link}")
                if target == ENGINEERING and label.lower() != fragment:
                    raise ValueError(f"mislabelled engineering route: {link}")
                routed.add((target, fragment))
    required = {(ENGINEERING, section) for section in ("investigation", "change", "operations", "delegation")}
    required.update((REFERENCES / name, "") for name in ("knowledge.md", "workspace.md"))
    required.add((REFERENCES / "workspace.md", "improvement"))
    required.update((p, "") for p in runtime if SKILLS in p.parents)
    missing = required - routed
    for path in runtime:
        if path.parent == REFERENCES and not any(target == path for target, _ in routed):
            missing.add((path, ""))
    if missing:
        raise ValueError(f"missing entry routes: {sorted(map(str, missing))}")


def snapshot() -> dict[Path, bytes]:
    """Read canonical inputs once. Mirror payloads always derive from those bytes."""
    files = {}

    def read(path):
        files[path] = read_required(ROOT / path)
        return files[path].decode("utf-8").replace("\r\n", "\n")

    entry = read(ENTRY)
    if not re.search(r"^\| Simple lookup [^|]+\| [^|]+\|$", entry, re.M):
        raise ValueError("missing simple lookup route")
    if "\n## Acceptance handoff\n" not in entry:
        raise ValueError("missing acceptance handoff")
    files[CLAUDE] = files[ENTRY]
    ordinary(ROOT / REFERENCES)
    for path in sorted((ROOT / REFERENCES).glob("*.md")):
        read(path.relative_to(ROOT))
    ordinary(ROOT / SKILLS)
    for directory in sorted((ROOT / SKILLS).iterdir()):
        path = SKILLS / directory.name / "SKILL.md"
        check_skill(path, read(path))
        if any(item.name != "SKILL.md" for item in directory.iterdir()):
            raise ValueError(f"unsupported skill resources: {directory}")
        files[MIRRORS / directory.name / "SKILL.md"] = files[path]
    names = {p.parent.name for p in files if SKILLS in p.parents}
    if not CORE <= names:
        raise ValueError(f"missing core skills: {sorted(CORE - names)}")
    check_links(files, set(files))
    return files


def check_docs(files, local):
    docs = {}
    for path in (ROOT / "README.md", ROOT / "evals/README.md"):
        if ordinary(path):
            docs[path.relative_to(ROOT)] = path.read_bytes()

    knowledge = ROOT / "knowledge"
    if ordinary(knowledge) and not ordinary(knowledge / "README.md"):
        raise ValueError("missing shared knowledge index")
    folders = [knowledge, ROOT / "docs"]
    folders.extend(ROOT / p.parent / "docs" for p in local if p.name == "README.md")
    while folders:
        folder = folders.pop()
        if not ordinary(folder):
            continue
        for path in folder.iterdir():
            if not ordinary(path):
                continue
            if path.is_dir():
                folders.append(path)
            elif path.suffix.lower() == ".md":
                docs[path.relative_to(ROOT)] = path.read_bytes()
    check_links({**files, **docs, **local}, set(files))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preflight(root, files, sync=False):
    """Return proposed writes with previous digests. Installation never replaces."""
    if not ordinary(root) or not root.is_dir():
        raise ValueError(f"expected an existing project directory: {root}")
    changes = []
    for relative, data in files.items():
        path = root / relative
        exists = ordinary(path)
        if (relative.name == "SKILL.md" and path.parent.exists()
                and any(p.name != path.name for p in path.parent.iterdir())):
            raise ValueError(f"unmanaged skill resources in {path.parent}")
        previous = None
        if exists:
            original = path.read_bytes()
            if original == data:
                continue
            if not sync:
                raise ValueError(f"conflict, preserving {path}")
            previous = hashlib.sha256(original).hexdigest()
        changes.append((path, data, previous))
    return changes


def publish(path, data, previous):
    ordinary(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not previous:
        with path.open("xb") as out:
            out.write(data)
        return
    # Only an explicitly reviewed mirror may be replaced. Recheck before commit.
    stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            stream.write(data)
        if not ordinary(path) or digest(path) != previous:
            raise ValueError(f"changed during sync: {path}")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="validate runtime, docs and mirrors")
    sync = commands.add_parser("sync", help="preview Claude mirrors", allow_abbrev=False)
    sync.add_argument("--replace", action="append", default=[], metavar="SHA256",
                      help="authorize replacing a reviewed mirror digest")
    install = commands.add_parser("install", help="preview a project snapshot", allow_abbrev=False)
    install.add_argument("project", type=Path)
    new = commands.add_parser("new-project", help="preview a new workspace project", allow_abbrev=False)
    new.add_argument("name", help="lowercase hyphenated directory name under projects/")
    for command in (sync, install, new):
        command.add_argument("--apply", action="store_true", help="write the previewed changes")
    args = parser.parse_args()
    files = snapshot()
    names = {p.parent.name for p in files if SKILLS in p.parents}
    check_scope(ROOT, names, installing=True)
    if ordinary(ROOT / MIRRORS):
        extra = {d.name for d in (ROOT / MIRRORS).iterdir()} - names
        if extra:
            raise ValueError(f"unmanaged Claude entries, review manually: {sorted(extra)}")

    local = workspace_files(ROOT, names)
    expected = {**files, **local}
    if args.command == "sync":
        mirrors = {p: data for p, data in expected.items()
                   if MIRRORS in p.parents or p.name == CLAUDE.name}
        changes = preflight(ROOT, mirrors, sync=True)
    else:
        if preflight(ROOT, expected):
            raise ValueError("missing mirrors, preview sync")
        if args.command == "check":
            check_docs(files, local)
            members = sorted(p.parent.as_posix() for p in local if p.name == "README.md")
            print(f"OK. {len(names)} skill pairs, {len(files)} runtime files, {len(members)} members")
            for member in members:
                print(member)
            return
        if args.command == "new-project":
            changes = preflight(ROOT, project_plan(ROOT, args.name))
        else:
            target = Path(os.path.abspath(args.project))
            if not ordinary(target) or not target.is_dir():
                raise ValueError(f"expected an existing project directory: {target}")
            # Compare identities as well as spelling (Windows extended and 8.3 paths).
            if target.is_relative_to(ROOT) or any(p.samefile(ROOT) for p in (target, *target.parents)):
                raise ValueError("use new-project for workspace members, install outside the workspace")
            check_scope(target, names, installing=True)
            changes = preflight(target, files)
    for path, _, previous in changes:
        print(f"replace {path}  {previous}" if previous else f"create {path}")
    if not args.apply:
        print(f"Preview only. {len(changes)} changes")
        return
    if args.command == "sync" and any(old and old not in args.replace for _, _, old in changes):
        raise ValueError("review the preview and supply --replace SHA256 for each changed mirror")
    for change in changes:
        publish(*change)
    print(f"Applied {len(changes)} changes")


if __name__ == "__main__":
    # Keep Windows legacy output encodings usable even for Unicode project paths.
    sys.stdout.reconfigure(errors="backslashreplace")
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"error: {error}")
