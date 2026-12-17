"""Prepare one isolated evaluation project. Never launch a model."""

import argparse
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


def main():
    prompts = json.loads((HERE / "prompts.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=prompts)
    parser.add_argument("target", type=Path, help="new folder under an existing temporary directory")
    parser.add_argument("--framework", type=Path, default=HERE.parent, help="V1 or V2 root")
    args = parser.parse_args()
    root = args.framework.resolve()
    files = {Path("AGENTS.md"): root / "AGENTS.md"}
    for pattern in ("CLAUDE.md", ".agents/references/*.md", ".agents/skills/*/SKILL.md",
                    ".claude/skills/*/SKILL.md"):
        for source in root.glob(pattern):
            files[source.relative_to(root)] = source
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
