"""Summarize blinded paired trials without calling a model or reading transcripts."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import statistics

from evidence import METRICS, STATES, validate
from workspace import ordinary


def summarize(records):
    pairs = defaultdict(dict)
    for row in records:
        if (row["schema"] != 1 or row["grade"] not in STATES or row["arm"] not in ("A", "B")
                or not row["evidence"].strip() or type(row["run"]) is not int or row["run"] < 1):
            raise ValueError("invalid result metadata")
        validate(row["profile"], row["metrics"])
        key = (row["profile"]["client"], row["case"], row["run"])
        if row["arm"] in pairs[key]:
            raise ValueError(f"duplicate trial: {key} {row['arm']}")
        pairs[key][row["arm"]] = row
    if not pairs:
        raise ValueError("no result.json files")
    groups = defaultdict(list)
    excluded = []
    for key, arms in sorted(pairs.items()):
        reason = None
        if len(arms) != 2:
            reason = "unpaired"
        else:
            a, b = arms["A"], arms["B"]
            if "invalid" in (a["grade"], b["grade"]):
                reason = "invalid trial"
            elif any(a[k] != b[k] for k in ("profile", "fixture", "request", "launch")):
                reason = "unmatched conditions"
            elif "unknown" in {v.strip().lower() for v in a["profile"].values()}:
                reason = "unknown conditions"
        if reason:
            excluded.append({"trial": key, "reason": reason})
        else:
            groups[key[0]].append(arms)

    results = {}
    for client, trials in groups.items():
        counts = Counter()
        for arm in trials:
            a, b = arm["A"]["grade"], arm["B"]["grade"]
            if "unverified" in (a, b):
                counts["unverified"] += 1
            elif a == b:
                counts["tie"] += 1
            else:
                counts["B_win" if b == "pass" else "A_win"] += 1
        stats = {"pairs": len(trials), "outcomes": dict(counts)}
        for side in ("A", "B"):
            rows = [trial[side] for trial in trials]
            first = [r for r in rows if r["run"] == 1]
            repeats = defaultdict(list)
            for row in rows:
                repeats[row["case"]].append(row["grade"])
            stats[side] = {
                "first_pass": sum(r["grade"] == "pass" for r in first),
                "first_total": len(first), "grades": dict(Counter(r["grade"] for r in rows)),
                "repeat_passes": {case: [grades.count("pass"), len(grades)]
                                   for case, grades in repeats.items() if len(grades) > 1},
                "scope_mismatches": sum(bool(r["scope_mismatches"]) for r in rows),
            }
        stats["paired_metrics"] = {}
        for metric in METRICS:
            values = [(t["A"]["metrics"].get(metric), t["B"]["metrics"].get(metric)) for t in trials]
            valid = [(a, b) for a, b in values if a is not None and b is not None]
            if valid:
                diffs = [b - a for a, b in valid]
                stats["paired_metrics"][metric] = {
                    "n": len(valid), "median_A": statistics.median(a for a, b in valid),
                    "median_B": statistics.median(b for a, b in valid),
                    "B_minus_A": [min(diffs), statistics.median(diffs), max(diffs)],
                }
        results[client] = stats
    return {"clients": results, "excluded": excluded}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="parent containing one folder per trial")
    directory = parser.parse_args().directory
    try:
        files = [item / "result.json" for item in directory.iterdir()
                 if ordinary(item) and item.is_dir() and ordinary(item / "result.json")]
        rows = [json.loads(path.read_text(encoding="utf-8")) for path in files]
        print(json.dumps(summarize(rows), indent=2, allow_nan=False))
    except (KeyError, TypeError, AttributeError, ValueError, OSError) as error:
        parser.error(f"cannot aggregate trials: {error}")


if __name__ == "__main__":
    main()
