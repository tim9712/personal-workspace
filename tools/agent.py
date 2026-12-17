"""Validate the workspace, generate Claude mirrors or install a portable snapshot."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SKILLS = Path(".agents/skills")
MIRRORS = Path(".claude/skills")
REFERENCES = Path(".agents/references")
ENGINEERING = REFERENCES / "engineering.md"
ENTRY = Path("AGENTS.md")
CLAUDE = Path("CLAUDE.md")
CORE = {"trace-runtime", "compare-results", "verify-change"}
YAML_LITERALS = {"true", "false", "null", "yes", "no", "on", "off"}
RESERVED_NAMES = YAML_LITERALS | {"synced", "anthropic-skills"}
SHADOWS = ("AGENTS.override.md", ".claude/CLAUDE.md", "CLAUDE.local.md",
           ".claude/AGENTS.md", ".claude/rules")
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\n]+)\)")


def ordinary(path: Path) -> bool:
    """Return existence without following links or Windows reparse points."""
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            return False
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError(f"redirected path: {part}")
        if not stat.S_ISDIR(info.st_mode) and not (
            part == path and stat.S_ISREG(info.st_mode)
        ):
            raise ValueError(f"unexpected file type: {part}")
    return True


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
    required.add((REFERENCES / "knowledge.md", ""))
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
        if not ordinary(ROOT / path):
            raise ValueError(f"missing {path}")
        files[path] = (ROOT / path).read_bytes()
        body = files[path].decode("utf-8").replace("\r\n", "\n")
        if not body.strip():
            raise ValueError(f"empty {path}")
        return body

    read(ENTRY)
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


def check_docs(files):
    docs = {}
    ordinary(ROOT / "docs")
    for path in [ROOT / "README.md", ROOT / "evals/README.md", *(ROOT / "docs").glob("*.md")]:
        if ordinary(path):
            docs[path.relative_to(ROOT)] = path.read_bytes()
    check_links({**files, **docs}, set(files))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_local_names(root, names, *, installing=False):
    """Inspect grouped skills too. Never follow redirected skill directories."""
    for base in (SKILLS, MIRRORS):
        directory = root / base
        pending = [directory] if ordinary(directory) else []
        while pending:
            folder = pending.pop()
            for item in folder.iterdir():
                if ordinary(item) and item.is_dir():
                    pending.append(item)
            source = folder / "SKILL.md"
            if not ordinary(source):
                continue
            if installing and folder.parent == directory and folder.name in names:
                continue  # Exact destination bytes are checked in preflight.
            if folder.name in names:
                raise ValueError(f"competing skill directory: {source}")
            with source.open(encoding="utf-8-sig") as stream:
                if stream.readline().strip() != "---":
                    continue
                for line in stream:
                    if line.strip() == "---":
                        break
                    field = re.match(r"""^\s*(?:name|'name'|"name")\s*:\s*(.*)$""", line)
                    if field:
                        match = re.fullmatch(r"""(['"]?)([\w-]+)\1\s*(?:#.*)?""", field[1])
                        if not match:
                            raise ValueError(f"review unsupported skill name: {source}")
                        if match[2] in names:
                            raise ValueError(f"competing skill named {match[2]} in {source}")


def preflight(root, files, sync=False):
    """Return proposed writes with previous digests. Installation never replaces."""
    if not ordinary(root) or not root.is_dir():
        raise ValueError(f"expected an existing project directory: {root}")
    for shadow in SHADOWS:
        if ordinary(root / shadow):
            raise ValueError(f"review competing instructions first: {root / shadow}")
    if root != ROOT:
        check_local_names(root, {p.parent.name for p in files if p.name == "SKILL.md"},
                          installing=True)
    changes = []
    for relative, data in files.items():
        path = root / relative
        exists = ordinary(path)
        if relative.name == "SKILL.md":
            if MIRRORS in relative.parents:
                command = root / ".claude/commands" / (path.parent.name + ".md")
                if ordinary(command):
                    raise ValueError(f"competing command: {command}")
            if path.parent.exists() and any(p.name != path.name for p in path.parent.iterdir()):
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
    for command in (sync, install):
        command.add_argument("--apply", action="store_true", help="write the previewed changes")
    args = parser.parse_args()
    files = snapshot()
    mirrors = {p: data for p, data in files.items() if MIRRORS in p.parents or p == CLAUDE}
    ordinary(ROOT / MIRRORS)
    if (ROOT / MIRRORS).exists():
        extra = {d.name for d in (ROOT / MIRRORS).iterdir()} - {p.parent.name for p in mirrors if p != CLAUDE}
        if extra:
            raise ValueError(f"unmanaged Claude entries, review manually: {sorted(extra)}")
    if args.command == "sync":
        changes = preflight(ROOT, mirrors, sync=True)
    else:
        if preflight(ROOT, files):
            raise ValueError("missing mirrors, preview sync")
        if args.command == "check":
            check_docs(files)
            print(f"OK. {len(mirrors) - 1} skill pairs, {len(files)} runtime files")
            return
        changes = preflight(Path(os.path.abspath(args.project)), files)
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
