"""Workspace layout, conflict detection and project planning. No writes."""

import os
from pathlib import Path
import re
import stat


SKILLS = Path(".agents/skills")
MIRRORS = Path(".claude/skills")
ENTRY = Path("AGENTS.md")
CLAUDE = Path("CLAUDE.md")
SHADOWS = ("AGENTS.override.md", ".claude/CLAUDE.md", "CLAUDE.local.md",
           ".claude/AGENTS.md", ".claude/rules")
PROJECTS = Path("projects")
PACKAGES = Path("packages")


def redirected(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def ordinary(path: Path) -> bool:
    """Return existence without following links or Windows reparse points."""
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            return False
        if redirected(info):
            raise ValueError(f"redirected path: {part}")
        if not stat.S_ISDIR(info.st_mode) and not (
            part == path and stat.S_ISREG(info.st_mode)
        ):
            raise ValueError(f"unexpected file type: {part}")
    return True


def read_required(path: Path) -> bytes:
    if not ordinary(path):
        raise ValueError(f"missing {path}")
    data = path.read_bytes()
    if not data.decode("utf-8").strip():
        raise ValueError(f"empty {path}")
    return data


def check_declared_name(source: Path, names: set[str]):
    """Accept simple top-level declarations. Flag ambiguous YAML for manual review."""
    with source.open(encoding="utf-8-sig") as stream:
        if stream.readline().strip() != "---":
            return
        indent = None
        for line in stream:
            if line.rstrip() == "---":
                return
            text = line.lstrip()
            if not text or text.startswith("#"):
                continue
            depth = len(line) - len(text)
            if indent is None:
                indent = depth
            if depth > indent:
                continue  # Nested metadata or block text, including literal delimiters.
            if depth < indent or text.startswith(("{", "[", "?", "<<:", "!", "&", "*")):
                raise ValueError(f"review unsupported skill header: {source}")
            field = re.match(r"""(?:name|'name'|"name")\s*:\s*(.*)$""", text)
            if field:
                match = re.fullmatch(r"""(['"]?)([\w-]+)\1\s*(?:#.*)?""", field[1])
                if not match:
                    raise ValueError(f"review unsupported skill name: {source}")
                if match[2] in names:
                    raise ValueError(f"competing skill named {match[2]} in {source}")
    raise ValueError(f"unterminated skill header: {source}")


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
            check_declared_name(source, names)


def check_scope(root: Path, names: set[str], *, installing=False):
    """Check a directory contributing to the same client instruction chain."""
    for shadow in SHADOWS:
        if ordinary(root / shadow):
            raise ValueError(f"review competing instructions first: {root / shadow}")
    for name in names:
        command = root / ".claude/commands" / (name + ".md")
        if ordinary(command):
            raise ValueError(f"competing command: {command}")
    check_local_names(root, names, installing=installing)


def validate_name(name: str):
    if (len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)
            or re.fullmatch(r"con|prn|aux|nul|com[1-9]|lpt[1-9]", name)):
        raise ValueError(f"expected a portable lowercase project name: {name!r}")


def member_scopes(member: Path):
    """Find descendant instructions without reading source files or following redirects."""
    pending = [member]
    while pending:
        folder = pending.pop()
        with os.scandir(folder) as entries:
            children = list(entries)
        names = {child.name.lower() for child in children}
        if ".git" in names:
            raise ValueError(f"nested repository: {folder}")
        if folder == member or names.intersection((
            ".agents", ".claude", "agents.md", "claude.md", "agents.override.md", "claude.local.md",
        )):
            yield folder
        for entry in children:
            name = entry.name.lower()
            if name.startswith(".") or name in {"__pycache__", "node_modules", "venv"}:
                continue
            if entry.is_dir(follow_symlinks=False):
                # Windows junctions can look like ordinary directories to scandir.
                if not redirected(entry.stat(follow_symlinks=False)):
                    pending.append(Path(entry.path))


def member_files(root: Path, member: Path, names: set[str], *, project: bool):
    """Return authoritative declarations and the exact expected mirror bytes."""
    files = {}
    for scope in member_scopes(member):
        check_scope(scope, names)
        if scope == member:
            readme = member / "README.md"
            files[readme.relative_to(root)] = read_required(readme)
        entry = scope / ENTRY
        if not ordinary(entry):
            if (project and scope == member) or ordinary(scope / CLAUDE):
                raise ValueError(f"missing {entry}")
            continue
        data = read_required(entry)
        relative = scope.relative_to(root)
        files[relative / ENTRY] = files[relative / CLAUDE] = data
    return files


def workspace_files(root: Path, names: set[str]) -> dict[Path, bytes]:
    """Register direct child directories. Keep local files out of external installs."""
    files = {}
    for base in (PROJECTS, PACKAGES):
        parent = root / base
        if not ordinary(parent):
            continue
        check_scope(parent, names)
        if any(ordinary(parent / item) for item in (".git", ENTRY, CLAUDE)):
            raise ValueError(f"review unexpected group-level repository or instructions: {parent}")
        for member in sorted(parent.iterdir()):
            if not ordinary(member) or not member.is_dir() or member.name.startswith("."):
                continue
            validate_name(member.name)
            files.update(member_files(root, member, names, project=base == PROJECTS))
    return files


def project_plan(root: Path, name: str) -> dict[Path, bytes]:
    """Return only local project files. Never merge into an existing directory."""
    validate_name(name)
    folder = PROJECTS / name
    if ordinary(root / folder):
        raise ValueError(f"project path already exists: {folder}")
    entry = (
        f"# {name}\n\n"
        f"Scope changes to projects/{name}/ unless the task includes other owners. "
        "Use the workspace rules and shared skills. Keep local conventions here. "
        "Consult the project README for setup, entry points and verification when needed.\n"
    ).encode()
    readme = (
        f"# {name}\n\n"
        "This project shares the workspace Git history and agent skills. "
        "Start with one runnable example and an independently known result. "
        "Record setup, run and test commands here as they are verified.\n"
    ).encode()
    return {folder / ENTRY: entry, folder / CLAUDE: entry, folder / "README.md": readme}
