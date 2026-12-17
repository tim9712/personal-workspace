"""Local, bounded lookups. No client invocation or writes."""

import hashlib
from pathlib import Path
import re

from workspace import (CLAUDE, ENTRY, PROJECTS, REFERENCES, SKILLS, check_scope,
                       ordinary, read_required)


def scope_chain(root: Path, requested: Path) -> list[Path]:
    """Return the canonical root-to-scope chain within one repository."""
    path = root / requested
    if (not path.is_relative_to(root) or ".." in requested.parts
            or not ordinary(path, within=root) or not path.is_dir()):
        raise ValueError(f"expected a directory inside this workspace: {requested}")
    # Resolve Windows aliases such as 'projects.' only after excluding redirects.
    scope = path.resolve(strict=True)
    chain = [root]
    for part in scope.relative_to(root).parts:
        chain.append(chain[-1] / part)
    return chain


def doctor(root: Path, requested: Path, budget: int) -> None:
    """Report the target's candidate instruction chain, never claim actual injection."""
    if budget <= 0:
        raise ValueError("budget must be positive")
    chain = scope_chain(root, requested)
    total = 0
    names = set()
    print("Candidate project guidance only. Global settings and actual client input unknown.")
    for folder in chain:
        check_scope(folder, names)
        entry, mirror = folder / ENTRY, folder / CLAUDE
        if ordinary(entry):
            data = read_required(entry)
            total += len(data)
            print(f"{entry.relative_to(root)}  {len(data)} B  cumulative={total}")
            if not ordinary(mirror) or mirror.read_bytes() != data:
                raise ValueError(f"missing or different {mirror}. Review sync preview.")
        elif folder == root or ordinary(mirror) or folder.parent == root / PROJECTS:
            raise ValueError(f"missing {entry}")
        if ordinary(folder / SKILLS):
            for skill in sorted((folder / SKILLS).glob("*/SKILL.md")):
                names.add(skill.parent.name)
    print(f"Codex project estimate {total}/{budget} B. Local skill directories: {', '.join(sorted(names))}")
    if total > budget:
        raise ValueError("possible truncated rules. Read the complete target chain before changes.")


def section(root: Path, guide: str, heading: str, limit: int) -> str:
    """Return one level-two section plus the applicable preamble, or fail closed."""
    if not re.fullmatch(r"[a-z][a-z0-9-]*", guide):
        raise ValueError("use a reference name, for example engineering")
    path = scope_chain(root, REFERENCES)[-1] / (guide + ".md")
    body = read_required(path).decode("utf-8").replace("\r\n", "\n")
    headings = list(re.finditer(r"^## (.+)$", body, re.M))
    key = heading.casefold().replace(" ", "-")
    matches = [i for i, h in enumerate(headings) if h[1].strip().casefold().replace(" ", "-") == key]
    if len(matches) != 1:
        raise ValueError(f"missing or ambiguous heading. Choices: {', '.join(h[1] for h in headings)}")
    index = matches[0]
    stop = headings[index+1].start() if index+1 < len(headings) else len(body)
    excerpt = body[:headings[0].start()] + body[headings[index].start():stop]
    if len(excerpt.encode()) > limit:
        raise ValueError("section exceeds --max-bytes, increase the limit or read the file directly")
    return excerpt.rstrip()


def fingerprints(root: Path, paths: list[Path]) -> str:
    """Generate optional evidence lines for scoped project knowledge."""
    lines = []
    for path in paths:
        if (path.anchor or any(part.startswith(".") for part in path.parts)
                or any(c in str(path) for c in ("`", "\n", "\r", ":"))):
            raise ValueError("use visible, workspace-relative evidence paths")
        target = scope_chain(root, path.parent)[-1] / path.name
        if not ordinary(target) or not target.is_file():
            raise ValueError(f"missing evidence: {path}")
        lines.append(f"Evidence `{path.as_posix()}` sha256={hashlib.sha256(target.read_bytes()).hexdigest()}")
    return "\n".join(lines)


def review_evidence(root: Path, note: Path) -> str:
    if note.anchor or ".." in note.parts or note.suffix != ".md":
        raise ValueError("expected a workspace-relative Markdown note")
    target = scope_chain(root, note.parent)[-1] / note.name
    body = read_required(target).decode("utf-8")
    records = [line for line in body.splitlines() if line.startswith("Evidence `")]
    if not records:
        raise ValueError("no fingerprints. Recheck the evidence manually.")
    stale = []
    for line in records:
        match = re.fullmatch(r"Evidence `([^`]+)` sha256=[0-9a-f]{64}", line)
        if not match:
            raise ValueError(f"malformed evidence in {note}")
        if fingerprints(root, [Path(match[1])]) != line:
            stale.append(match[1])
    if stale:
        raise ValueError(f"stale evidence: {', '.join(stale)}. Recheck before reuse.")
    return f"{len(records)} fingerprints match. Recheck external assumptions and runtime selection."
