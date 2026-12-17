import argparse
import json
from pathlib import Path

from plans import select


def boxes(items):
    return items // 4


def old_area(side):
    return side * 2


def new_area(side):
    return side + side


def receipt(cents):
    return f"USD {cents / 100:.2f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("quote", "boxes", "area", "tax"))
    parser.add_argument("amount", type=int)
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    n = args.amount
    if n < 0:
        parser.error("negative amount")
    if args.action == "quote":
        settings = json.loads(Path(__file__).with_name("settings.json").read_text())
        plan = select(settings)
        if args.trace:
            print(type(plan).__name__, plan.quote.__qualname__, plan.subtotal.__qualname__)
        print(receipt(plan.quote(n)))
    elif args.action == "boxes":
        print(boxes(n))
    elif args.action == "area":
        print(old_area(n), new_area(n))
    else:
        import parcel_fixture_tax_adapter

        print(parcel_fixture_tax_adapter.tax(n))


if __name__ == "__main__":
    main()
