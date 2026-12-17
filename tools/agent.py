"""Validate the workspace, generate Claude mirrors or install a portable snapshot."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from workspace import (CLAUDE, ENTRY, MIRRORS, REFERENCES, SKILLS, check_scope,
                       ordinary, project_plan, read_required, runtime_paths,
                       skill_files, workspace_files)


ROOT = Path(__file__).resolve().parents[1]
ENGINEERING = REFERENCES / "engineering.md"
CORE = {"trace-runtime", "compare-results", "verify-change"}
YAML_LITERALS = {"true", "false", "null", "yes", "no", "on", "off"}
RESERVED_NAMES = YAML_LITERALS | {"synced", "anthropic-skills"}
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\n]+)\)")


def check_entry(entry: str):
    """Bind stable intent rows to their first destination, not just a set of links."""
    rows = re.findall(r"^\| ([^|\n]+?) \| ([^|\n]+?) \|$", entry, re.M)
    intents = {
        "Simple lookup": None,
        "Runtime dispatch": SKILLS / "trace-runtime/SKILL.md",
        "Numerical discrepancy": SKILLS / "compare-results/SKILL.md",
        "Independent acceptance": SKILLS / "verify-change/SKILL.md",
        "Bug investigation": f"{ENGINEERING.as_posix()}#investigation",
        "Feature, fix": f"{ENGINEERING.as_posix()}#change",
        "Pipeline,": f"{ENGINEERING.as_posix()}#operations",
        "Parallel work": f"{ENGINEERING.as_posix()}#delegation",
        "Recurring mistake": f"{REFERENCES.as_posix()}/workspace.md#improvement",
        "New project": REFERENCES / "workspace.md",
        "Onboarding": REFERENCES / "knowledge.md",
    }
    for intent, expected in intents.items():
        choices = [step for name, step in rows if name.startswith(intent)]
        if len(choices) != 1:
            raise ValueError(f"missing or duplicate intent: {intent}")
        link = LINK.search(choices[0])
        if expected is None:
            if link or "directly" not in choices[0]:
                raise ValueError("missing direct lookup route")
        elif not link or link[2] != str(expected).replace("\\", "/"):
            raise ValueError(f"wrong route for {intent}: expected {expected}")
    check_handoff(entry)


def check_handoff(entry: str):
    """Check the handoff's required concepts without fixing sentence order or line wrapping."""
    visible = re.sub(r"<!--.*?-->", "", entry, flags=re.S)
    sections = re.findall(r"^## Acceptance handoff[ \t]*(?:\n|\Z)(.*?)(?=^#{1,2} |\Z)", visible, re.M | re.S)
    if len(sections) != 1:
        raise ValueError("expected one acceptance handoff section")
    body = " ".join(sections[0].casefold().split())
    requirements = {
        "invitation": (r"(fresh|new)[ -]session", r"prompt", r"pasted?|copy(?:able|ing)?|copied"),
        "target": (r"(project|workspace) (path|root)", r"revision|commit|tree", r"goal|objective"),
        "criteria": (r"criteria|requirements", r"references?|design"),
        "execution": (r"entry[ -]?points?", r"inputs?", r"commands?",
                      r"prerequisites?|setup", r"limits?|constraints?"),
        "verification": (r"verify-change", r"read[ -]only"),
        "coverage": (r"normal|happy path",
                     r"boundar(?:y|ies)|edge cases?|failure (?:checks?|cases?|paths?|tests?|modes?)"),
        "report": (r"per[ -]criterion|(?:each|every) criterion", r"evidence", r"reproduc(e|tion)|repro"),
    }
    # Related cues must appear together. Commas, parentheses and word order
    # carry no significance here, but a separate sentence about review does.
    related = {
        "independence": (r"independent(?:ly)?", r"expectations?|expected (?:results?|outcomes?|outputs?)"),
        "statuses": (r"pass(ed)?", r"fail(ed)?", r"unverified"),
        "omit verdict": (r"omit(?:ted)?|excluded?|(?:leave|keep)\b.*\bout|withhold|without|no|never|not|don['’]t",
                         r"verdicts?|conclusions?|judge?ments?|assessments?|pass/fail"),
    }

    def contains(text, cues):
        return all(re.search(rf"\b(?:{cue})\b", text) for cue in cues)

    sentences = re.split(r"[.!?]+", body)
    missing = [label for label, cues in requirements.items() if not contains(body, cues)]
    missing.extend(label for label, cues in related.items()
                   if not any(contains(sentence, cues) for sentence in sentences))
    if missing:
        raise ValueError(f"incomplete acceptance handoff: {', '.join(missing)}")


def skill_names(files):
    return {p.parent.name for p in files if p.name == "SKILL.md" and p.parent.parent == SKILLS}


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
    links = {}
    for path, data in files.items():
        if path.suffix.lower() != ".md":
            continue
        for label, link in LINK.findall(data.decode("utf-8")):
            if link.startswith(("https://", "http://")):
                continue
            name, _, fragment = link.partition("#")
            target = Path(os.path.normpath(path.parent / name)) if name else path
            if target not in files and path not in runtime and not fragment:
                if not target.anchor and ".." not in target.parts and ordinary(ROOT / target, within=ROOT):
                    continue
            if target not in files or (path in runtime and target not in runtime):
                raise ValueError(f"missing or nonportable link in {path}: {link}")
            if fragment:
                headings = re.findall(r"^#+ (.+)$", files[target].decode("utf-8"), re.M)
                if fragment not in {h.strip().lower().replace(" ", "-") for h in headings}:
                    raise ValueError(f"missing heading in {path}: {link}")
            links.setdefault(path, set()).add(target)
            if path in (ENTRY, REFERENCES / "catalog.md"):
                if target.parent.parent == SKILLS and label != target.parent.name:
                    raise ValueError(f"mislabelled skill route: {link}")
                if target == ENGINEERING and label.lower() != fragment:
                    raise ValueError(f"mislabelled engineering route: {link}")
    missing = set()
    catalog = REFERENCES / "catalog.md"
    indexed = links.get(catalog, set())
    if any(p.parent.parent != SKILLS for p in indexed):
        raise ValueError("catalog entries must point directly to skill files")
    entry_links = links.get(ENTRY, set())
    for path in runtime:
        if path.parent == REFERENCES and path not in entry_links:
            missing.add(path)
        if path.parent.parent == SKILLS and path not in entry_links | indexed:
            missing.add(path)
        if SKILLS in path.parents or MIRRORS in path.parents:
            if path.name != "SKILL.md" and path not in links.get(path.parent.parent / "SKILL.md", set()):
                raise ValueError(f"link resource directly from its SKILL.md: {path}")
    if missing:
        raise ValueError(f"missing entry routes: {sorted(map(str, missing))}")


def snapshot() -> dict[Path, bytes]:
    """Read canonical inputs once. Mirror payloads always derive from those bytes."""
    files = {}

    for path in sorted(runtime_paths(ROOT, mirrors=False)):
        data = read_required(ROOT / path)
        files[path] = data
        body = data.decode("utf-8").replace("\r\n", "\n")
        if path == ENTRY:
            check_entry(body)
        if SKILLS in path.parents:
            if path.name == "SKILL.md":
                check_skill(path, body)
            files[MIRRORS / path.relative_to(SKILLS)] = data
    files[CLAUDE] = files[ENTRY]
    names = skill_names(files)
    if not CORE <= names:
        raise ValueError(f"missing core skills: {sorted(CORE - names)}")
    check_links(files, set(files))
    return files


def check_docs(files, local):
    docs = {}
    for path in (ROOT / "README.md", ROOT / "evals/README.md"):
        if ordinary(path, within=ROOT):
            docs[path.relative_to(ROOT)] = path.read_bytes()

    knowledge = ROOT / "knowledge"
    if ordinary(knowledge, within=ROOT) and not ordinary(knowledge / "README.md"):
        raise ValueError("missing shared knowledge index")
    folders = [knowledge, ROOT / "docs"]
    folders.extend(ROOT / p.parent / "docs" for p in local if p.name == "README.md")
    while folders:
        folder = folders.pop()
        if not ordinary(folder, within=ROOT):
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
        exists = ordinary(path, within=root)
        if relative.name == "SKILL.md":
            for item in skill_files(root, path.parent):
                if relative.parent / item not in files:
                    raise ValueError(f"unmanaged skill resource: {path.parent / item}")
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


def review_sync(changes, *, apply, plan):
    """Bind the complete sorted batch to this checkout, including new files."""
    entries = []
    for path, data, old in changes:
        relative = path.relative_to(ROOT)
        source = (SKILLS / relative.relative_to(MIRRORS) if MIRRORS in relative.parents
                  else relative.with_name(ENTRY.name))
        action = "replace" if old else "create"
        new = hashlib.sha256(data).hexdigest()
        entries.append([relative.as_posix(), action, old, new])
        print(f"{action} {relative} from {source}  old={old or 'absent'} new={new}")
    manifest = ["sync-v1", os.path.normcase(str(ROOT)), sorted(entries)]
    encoded = json.dumps(manifest, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(encoded).hexdigest()
    if changes and not apply:
        print(f"Plan SHA256: {digest}")
        print(f"After review: python -B tools/agent.py sync --apply --plan {digest}")
    if apply and (changes or plan is not None) and plan != digest:
        raise ValueError("missing or stale sync plan. Nothing written. Preview sync again and review the batch.")


def publish(root, path, data, previous):
    ordinary(path, within=root)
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
        if not ordinary(path, within=root) or digest(path) != previous:
            raise ValueError(f"changed during sync: {path}")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="validate runtime, docs and mirrors")
    doctor = commands.add_parser("doctor", help="inspect just one launch path, without calling a client")
    doctor.add_argument("scope", type=Path, nargs="?", default=Path("."))
    doctor.add_argument("--budget", type=int, default=32768, help="Codex project instruction budget in bytes")
    mapping = commands.add_parser("map", help="rank local source files and show static import edges")
    mapping.add_argument("scope", type=Path, help="one project or source directory")
    mapping.add_argument("query", nargs="*", help="optional literal search terms")
    mapping.add_argument("--limit", type=int, default=12)
    mapping.add_argument("--lsp", type=Path, help="optional saved workspace/symbol JSON result")
    context = commands.add_parser("context", help="read a reference section or check knowledge sources")
    context.add_argument("guide", nargs="?")
    context.add_argument("heading", nargs="?")
    context.add_argument("--max-bytes", type=int, default=8192)
    operation = context.add_mutually_exclusive_group()
    operation.add_argument("--fingerprint", type=Path, nargs="+")
    operation.add_argument("--review", type=Path)
    sync = commands.add_parser("sync", help="preview Claude mirrors", allow_abbrev=False)
    sync.add_argument("--plan", metavar="SHA256", help="apply only the exact reviewed sync preview")
    sync.add_argument("--replace", action="append", help=argparse.SUPPRESS)
    install = commands.add_parser("install", help="preview a project snapshot", allow_abbrev=False)
    install.add_argument("project", type=Path)
    new = commands.add_parser("new-project", help="preview a new workspace project", allow_abbrev=False)
    new.add_argument("name", help="lowercase hyphenated directory name under projects/")
    for command in (sync, install, new):
        command.add_argument("--apply", action="store_true", help="write the previewed changes")
    args = parser.parse_args()
    if args.command == "map":
        from retrieval import render
        print(render(ROOT, args.scope, " ".join(args.query), args.limit, args.lsp))
        return
    if args.command in ("doctor", "context"):
        import guidance
        if args.command == "doctor":
            guidance.doctor(ROOT, args.scope, args.budget)
        elif args.guide and (args.fingerprint or args.review):
            parser.error("select a section or one evidence operation")
        elif args.fingerprint:
            print(guidance.fingerprints(ROOT, args.fingerprint))
        elif args.review:
            print(guidance.review_evidence(ROOT, args.review))
        elif args.guide and args.heading:
            print(guidance.section(ROOT, args.guide, args.heading, args.max_bytes))
        else:
            parser.error("example: context engineering investigation")
        return
    if args.command == "sync":
        if args.replace:
            raise ValueError("--replace retired. Preview sync and use --apply --plan SHA256")
        if args.plan is not None and not args.apply:
            parser.error("--plan requires --apply")
    files = snapshot()
    names = skill_names(files)
    check_scope(ROOT, names, installing=True)
    if ordinary(ROOT / MIRRORS, within=ROOT):
        extra = {d.name for d in (ROOT / MIRRORS).iterdir()} - names
        if extra:
            raise ValueError(f"unmanaged Claude entries, review manually: {sorted(extra)}")

    local = workspace_files(ROOT, names)
    expected = {**files, **local}
    target = ROOT
    if args.command == "sync":
        mirrors = {p: data for p, data in expected.items()
                   if MIRRORS in p.parents or p.name == CLAUDE.name}
        changes = preflight(target, mirrors, sync=True)
        review_sync(changes, apply=args.apply, plan=args.plan)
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
            changes = preflight(target, project_plan(ROOT, args.name))
        else:
            target = Path(os.path.abspath(args.project))
            if not ordinary(target) or not target.is_dir():
                raise ValueError(f"expected an existing project directory: {target}")
            # Compare identities as well as spelling (Windows extended and 8.3 paths).
            if target.is_relative_to(ROOT) or any(p.samefile(ROOT) for p in (target, *target.parents)):
                raise ValueError("use new-project for workspace members, install outside the workspace")
            check_scope(target, names, installing=True)
            changes = preflight(target, files)
        for path, _, _ in changes:
            print(f"create {path}")
    if not args.apply:
        print(f"Preview only. {len(changes)} changes")
        return
    for index, change in enumerate(changes):
        try:
            publish(target, *change)
        except (OSError, ValueError) as error:
            pending = [str(item[0]) for item in changes[index:]]
            raise ValueError(f"{error}. Completed {index}. Inspect failed and pending paths: {pending}") from error
        print(f"Written {change[0]}")
    print(f"Applied {len(changes)} changes")


if __name__ == "__main__":
    # Keep Windows legacy output encodings usable even for Unicode project paths.
    sys.stdout.reconfigure(errors="backslashreplace")
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"error: {error}")
