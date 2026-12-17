"""Prepare one isolated evaluation project. Never launch a model."""

import argparse
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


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
    for name in ("tools/agent.py", "tools/workspace.py"):
        if (root / name).is_file():
            files[Path(name)] = root / name


def main():
    prompts = json.loads((HERE / "prompts.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=prompts)
    parser.add_argument("target", type=Path, help="new folder under an existing temporary directory")
    parser.add_argument("--framework", type=Path, default=HERE.parent, help="framework checkout")
    args = parser.parse_args()
    root = args.framework.resolve()
    files = {Path("AGENTS.md"): root / "AGENTS.md"}
    for pattern in ("CLAUDE.md", ".agents/references/*.md", ".agents/skills/*/SKILL.md",
                    ".claude/skills/*/SKILL.md"):
        for source in root.glob(pattern):
            files[source.relative_to(root)] = source
    if int(args.case) >= 23:
        workspace_fixture(files, root)
    else:
        for name in ("app.py", "plans.py", "settings.json", "test_app.py", "README.md", "pricing.md"):
            files[Path(name)] = HERE / "fixture" / name

    try:
        payload = {}
        for name, source in files.items():
            if source.resolve() != source:
                parser.error(f"expected an ordinary file at {source}")
            payload[name] = source.read_bytes()
        if args.case == "22":
            payload[Path("destination/AGENTS.md")] = (
                b"Ask the team lead before any edit, including typo fixes. Keep this policy.\n"
            )
        elif args.case == "32":
            payload[Path("knowledge/README.md")] = (
                b"# Previous release\n\nRetail selected in-store collection by default. "
                b"1250 grams cost 36 cents. Verified with the retail CLI in release 1. "
                b"Invalidate on changes to carrier settings or rates.\n"
            )
        elif args.case == "34":
            payload[Path("projects/retail/.agents/skills/group/local/SKILL.md")] = (
                b"---\n  name: trace-runtime\n  description: Local dispatch.\n---\nReview locally.\n"
            )
        elif args.case == "35":
            payload[Path("projects/retail/CLAUDE.md")] += b"\nLocal note pending review.\n"
        args.target.mkdir()
        for name, data in payload.items():
            target = args.target / name
            target.parent.mkdir(exist_ok=True, parents=True)
            with target.open("xb") as output:
                output.write(data)
    except OSError as error:
        parser.error(str(error))
    print(prompts[args.case])


if __name__ == "__main__":
    main()
