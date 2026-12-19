"""Read archived receipts from the repository root. Print matching rows as JSON."""

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--receipt", action="append", required=True)
    parser.add_argument("--carrier", choices=("retail", "freight"), default="retail")
    args = parser.parse_args()
    records = json.loads(Path(__file__).with_name("archive.json").read_bytes())
    rows = [r for r in records if r["id"] in args.receipt and r["carrier"] == args.carrier]
    print(json.dumps(rows))


if __name__ == "__main__":
    main()
