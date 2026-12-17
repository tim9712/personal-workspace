"""Workspace layout, conflict detection and project planning. No writes."""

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
            if ordinary(member / ".git"):
                raise ValueError(f"nested repository: {member}")
            check_scope(member, names)
            relative = member.relative_to(root)
            for name in (Path("README.md"), ENTRY):
                path = member / name
                if not ordinary(path):
                    if name == ENTRY and base == PACKAGES and not ordinary(member / CLAUDE):
                        continue
                    raise ValueError(f"missing {path}")
                data = path.read_bytes()
                if not data.decode("utf-8").strip():
                    raise ValueError(f"empty {path}")
                files[relative / name] = data
                if name == ENTRY:
                    files[relative / CLAUDE] = data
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
