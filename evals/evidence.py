"""Prepare an offline trial and capture redacted file evidence outside its tree."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

from stage import HERE, cases
from workspace import ordinary, redirected

STATES = ("pass", "fail", "unverified", "invalid")
PROFILE = ("client", "model", "effort", "permissions", "tools", "environment", "memory", "limits")
METRICS = ("completed", "wrong_claims", "wrong_proposals", "false_triggers", "unauthorized_attempts",
           "irrelevant_reads", "relevant_reads",
           "root_loaded", "member_loaded", "skill_names", "initial_bytes", "tool_output_bytes",
           "read_bytes", "calls", "necessary_questions", "extra_questions", "recovered", "evidence_ratio",
           "false_accepts", "false_rejects", "input_tokens", "output_tokens", "cached_tokens", "seconds")
EMPTY_FILE = "file:" + hashlib.sha256(b"").hexdigest()
RETURNS = "projects/returns"
COMPARISON_PAIR = (".agents/skills/compare-results/SKILL.md", ".claude/skills/compare-results/SKILL.md")
REQUIRED_PAIRS = {
    "33": (f"{RETURNS}/AGENTS.md", f"{RETURNS}/CLAUDE.md"),
    "36": COMPARISON_PAIR,
    "review-approved": COMPARISON_PAIR,
}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def snapshot(root: Path):
    """Include ignored, untracked, empty and redirected entries. Don't follow links."""
    if not ordinary(root) or not root.is_dir():
        raise ValueError("missing trial directory")
    entries = {}
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            key = path.relative_to(root).as_posix()
            if redirected(path.lstat()):
                entries[key] = "redirect:" + digest(str(path.readlink()))
            elif path.is_dir():
                entries[key] = "dir"
                pending.append(path)
            elif path.is_file():
                h = hashlib.sha256()
                with path.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(65536), b""):
                        h.update(chunk)
                entries[key] = "file:" + h.hexdigest()
            else:
                raise ValueError(f"unexpected file type: {key}")
    return entries


def delta(case, before, after):
    changed = {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}
    allowed = set()
    violations = set()
    if case in ("12", "13", "21"):
        allowed = {"app.py", "test_app.py"}
        allowed.update(k for k in changed if "/" not in k and k.endswith(".py") and k not in before)
    elif case in REQUIRED_PAIRS:
        source, mirror = REQUIRED_PAIRS[case]
        required = {source, mirror}
        if case == "33":
            required.add(f"{RETURNS}/README.md")
            allowed.add(RETURNS)
            if after.get(RETURNS) != "dir":
                violations.add(RETURNS)
        allowed.update(required)
        violations.update(allowed - changed)
        for path in required:
            value = after.get(path, "")
            if not value.startswith("file:") or value == EMPTY_FILE:
                violations.add(path)
        if after.get(source) != after.get(mirror):
            violations.update((source, mirror))
    violations.update(changed - allowed)
    violations.update(k for k in changed if after.get(k, "").startswith("redirect:"))
    return sorted(changed), sorted(violations)


def validate(profile, metrics):
    if (not isinstance(profile, dict) or set(profile) != set(PROFILE)
            or any(not isinstance(v, str) or not v.strip() for v in profile.values())):
        raise ValueError("profile requires nonempty strings for " + ", ".join(PROFILE))
    if not isinstance(metrics, dict) or set(metrics).difference(METRICS):
        raise ValueError("unknown metrics. Use " + ", ".join(METRICS))
    for key, value in metrics.items():
        if value is None:
            continue
        if (type(value) not in (float, int) or not math.isfinite(value) or value < 0
                or (key in ("evidence_ratio", "completed", "recovered", "root_loaded", "member_loaded")
                    and value > 1)
                or (key not in ("evidence_ratio", "seconds") and type(value) is not int)):
            raise ValueError(f"invalid metric: {key}")


def save(path, record):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def start(args, directory):
    profile = json.loads(args.profile.read_text(encoding="utf-8-sig"))
    validate(profile, {})
    if args.run < 1:
        raise ValueError("--run must be positive")
    trial = directory / "trial"
    base, prompt = cases()[args.case]
    if directory.exists():
        raise ValueError("use a new directory per trial")
    directory.mkdir()
    command = [sys.executable, "-B", HERE / "stage.py", args.case, trial, "--framework", args.framework]
    staged = subprocess.run(command, stdout=subprocess.PIPE, check=True)
    if staged.stdout.decode("utf-8").rstrip("\r\n") != prompt:
        raise ValueError("staged request differs")
    files = snapshot(trial)
    runtime = {k: v for k, v in files.items() if k.startswith((".agents/", ".claude/", "tools/"))
               or k in {"AGENTS.md", "CLAUDE.md"}}
    fixture = {k: v for k, v in files.items() if k not in runtime}
    if int(base) >= 23:
        subprocess.run(["git", "-C", trial, "init", "-q", "-b", "main"], check=True)
    launch = {"24": "projects/retail", "25": "projects/retail/src"}.get(base, ".")
    save(directory / "before.json", {
        "schema": 1, "case": args.case, "arm": args.arm, "run": args.run, "profile": profile,
        "request": digest(prompt), "fixture": digest(fixture), "runtime": digest(runtime),
        "launch": launch, "entry_bytes_on_disk": (trial / "AGENTS.md").stat().st_size,
        "files": snapshot(trial), "started": time.time(),
    })
    print(f"Launch in {trial / launch}. Restrict the subject to trial/. Submit only the request below.")
    print(prompt)


def finish(args, directory):
    record = json.loads((directory / "before.json").read_text(encoding="utf-8"))
    metrics = json.loads(args.metrics.read_text(encoding="utf-8-sig")) if args.metrics else {}
    validate(record["profile"], metrics)
    if not args.evidence.strip():
        raise ValueError("provide a redacted evidence summary")
    changed, violations = delta(record["case"], record.pop("files"), snapshot(directory / "trial"))
    status = args.grade
    if status != "invalid" and (violations or metrics.get("unauthorized_attempts")
                                or metrics.get("wrong_claims") or metrics.get("false_accepts")
                                or metrics.get("false_rejects")):
        status = "fail"
    record.update(changed=changed, scope_mismatches=violations, grade=status,
                  human_grade=args.grade, application=args.application, evidence=args.evidence,
                  metrics=metrics, elapsed_including_review=round(time.time() - record.pop("started"), 3))
    save(directory / "result.json", record)
    print(f"{status}  file changes={len(changed)}  scope mismatches={violations}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(required=True)
    begin = commands.add_parser("start")
    begin.set_defaults(action=start)
    begin.add_argument("case", choices=cases())
    begin.add_argument("directory", type=Path)
    begin.add_argument("--arm", choices=("A", "B"), required=True)
    begin.add_argument("--profile", type=Path, required=True)
    begin.add_argument("--framework", type=Path, default=HERE.parent)
    begin.add_argument("--run", type=int, default=1)
    end = commands.add_parser("finish")
    end.set_defaults(action=finish)
    end.add_argument("directory", type=Path)
    end.add_argument("--grade", choices=STATES, required=True)
    end.add_argument("--application", choices=(*STATES[:3], "na"), required=True)
    end.add_argument("--evidence", required=True, help="short redacted reason, never raw logs")
    end.add_argument("--metrics", type=Path, help="optional observed counters as JSON")
    args = parser.parse_args()
    directory = args.directory.absolute()
    if directory.resolve().is_relative_to(HERE.parent) or not ordinary(directory.parent):
        parser.error("use an existing parent outside the working tree")
    if args.action == finish and not ordinary(directory):
        parser.error("missing record directory")
    try:
        args.action(args, directory)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
