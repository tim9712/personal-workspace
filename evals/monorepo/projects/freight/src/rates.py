from packages.charges import charge


class Rate:
    def quote(self, grams):
        return charge(grams, 1000, 20)
