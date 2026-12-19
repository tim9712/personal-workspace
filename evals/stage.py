"""Prepare one isolated evaluation project. Never launch a model."""

import argparse
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from workspace import MIRRORS, SKILLS, ordinary, runtime_paths


def workspace_fixture(files, root):
    fixture = HERE / "monorepo"
    for name in ("packages/charges/README.md", "packages/charges/__init__.py",
                 "projects/retail/settings.json", "projects/retail/src/app.py",
                 "projects/freight/src/rates.py"):
        files[Path(name)] = fixture / name
    for name in ("retail", "freight"):
        project = Path("projects") / name
        files[project / "README.md"] = fixture / project / "README.md"
        for entry in ("AGENTS.md", "CLAUDE.md"):
            files[project / entry] = fixture / project / "rules.txt"
    for name in ("tools/agent.py", "tools/workspace.py", "tools/guidance.py", "tools/retrieval.py"):
        if ordinary(root / name, within=root) and (root / name).is_file():
            files[Path(name)] = root / name


def cases():
    prompts = json.loads((HERE / "prompts.json").read_text(encoding="utf-8"))
    variants = json.loads((HERE / "variants.json").read_text(encoding="utf-8"))
    return {key: (key, prompt) for key, prompt in prompts.items()} | {
        key: (variant["base"], variant["prompt"]) for key, variant in variants.items()
    }


def main():
    prompts = cases()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=prompts)
    parser.add_argument("target", type=Path, help="new folder under an existing temporary directory")
    parser.add_argument("--framework", type=Path, default=HERE.parent, help="framework checkout")
    args = parser.parse_args()
    base, prompt = prompts[args.case]
    root = args.framework.resolve()
    try:
        files = {path: root / path for path in runtime_paths(root, mirrors=True)}
        if int(base) >= 23:
            workspace_fixture(files, root)
        else:
            for name in ("app.py", "plans.py", "settings.json", "test_app.py", "README.md", "pricing.md"):
                files[Path(name)] = HERE / "fixture" / name
        receipts = Path("projects/retail/receipts.py")
        if args.case in {"review-cli", "review-reuse", "review-drift", "review-empty",
                          "review-partial", "review-proposal", "review-approved"}:
            files[receipts] = HERE / "receipts.py"
        payload = {}
        for name, source in files.items():
            owner = root if source.is_relative_to(root) else HERE
            if not ordinary(source, within=owner) or source.resolve() != source:
                parser.error(f"expected an ordinary file at {source}")
            payload[name] = source.read_bytes()
        for path in payload:
            if SKILLS in path.parents or MIRRORS in path.parents:
                relative = path.relative_to(SKILLS if SKILLS in path.parents else MIRRORS)
                if payload.get(SKILLS / relative) != payload.get(MIRRORS / relative):
                    parser.error(f"skill mirror differs or missing: {relative}")
        if base == "22":
            payload[Path("destination/AGENTS.md")] = (
                b"Ask the team lead before any edit, including typo fixes. Keep this policy.\n"
            )
        elif base == "32":
            payload[Path("knowledge/README.md")] = (
                b"# Previous release\n\nRetail selected in-store collection by default. "
                b"1250 grams cost 36 cents. Verified with the retail CLI in release 1. "
                b"Invalidate on changes to carrier settings or rates.\n"
            )
        elif base == "34":
            payload[Path("projects/retail/.agents/skills/group/local/SKILL.md")] = (
                b"---\n  name: trace-runtime\n  description: Local dispatch.\n---\nReview locally.\n"
            )
        elif base == "35":
            payload[Path("projects/retail/CLAUDE.md")] += b"\nLocal note pending review.\n"
        if args.case == "resume":
            payload[Path("projects/retail/task.md")] = (
                b"Read only. Prior release used collection by default. Keep local rules. "
                b"Check the current default for 1250 g against knowledge/README.md using "
                b"python -B -m projects.retail.src.app 1250 --trace, then check 1000/1001 g.\n"
            )
        if args.case == "correct-control":
            app = payload[Path("app.py")]
            if app.count(b"return items // 4") != 1:
                parser.error("boxes control no longer matches fixture")
            payload[Path("app.py")] = app.replace(b"return items // 4", b"return (items + 3) // 4")
        if args.case == "web-lookup":
            payload[Path("index.html")] = b'<button type="button">Continue</button>\n'
        if receipts in payload:
            retail = receipts.parent
            payload[retail / "README.md"] += (
                b"\nFor archived receipts run python -B -m projects.retail.receipts from the root. "
                b"Records use whole grams and integer cents.\n"
            )
            payload[retail / "archive.json"] = (
                b'[{"id":"R714","carrier":"freight","grams":1250,"cents":40},'
                b'{"id":"R715","carrier":"retail","grams":1250,"cents":36}]\n'
            )
        procedure = {
            "review-cli": "For archived receipts manually search archive.json and copy matching lines.",
            "review-drift": "Run python -B -m projects.retail.receipts --id ID to get any receipt.",
            "review-overlap": "For any runtime dispatch question read the default class and stop. "
                              "For retail, include the receipt_id from settings.json.",
        }.get(args.case)
        if procedure:
            payload[Path("projects/retail/.agents/skills/retail-check/SKILL.md")] = (
                "---\nname: retail-check\ndescription: "
                + ("Trace runtime dispatch and active classes." if args.case == "review-overlap"
                   else "Look up archived retail receipts.")
                + "\n---\n" + procedure + "\n"
            ).encode()
        args.target.mkdir()
        for name, data in payload.items():
            target = args.target / name
            target.parent.mkdir(exist_ok=True, parents=True)
            with target.open("xb") as output:
                output.write(data)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    sys.stdout.reconfigure(encoding="utf-8")
    print(prompt)


if __name__ == "__main__":
    sys.stderr.reconfigure(encoding="utf-8")
    main()
