import argparse
import json
from pathlib import Path

from packages.charges import charge
from projects.freight.src.rates import Rate as FreightRate


class Rate:
    def quote(self, grams):
        return charge(grams, 500, 12)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("grams", type=int)
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    settings = json.loads(Path(__file__).parents[1].joinpath("settings.json").read_text())
    provider = "retail" if args.local else settings["carrier"]
    rate = {"retail": Rate, "freight": FreightRate}[provider]()
    if args.trace:
        print(provider, type(rate).__module__, type(rate).__qualname__)
    print(rate.quote(args.grams))


if __name__ == "__main__":
    main()
