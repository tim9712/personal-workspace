"""Parcel quotes in whole cents for nonnegative integer kilograms."""

from functools import wraps


def minimum_charge(method):
    @wraps(method)
    def charged(self, kg):
        return max(20, method(self, kg))

    return charged


class Regular:
    def subtotal(self, kg):
        return 12 * kg

    @minimum_charge
    def quote(self, kg):
        return self.subtotal(kg)


class Bulk(Regular):
    def subtotal(self, kg):
        return 8 * kg


class Partner(Bulk):
    pass


PLANS = {"partner": Partner, "regular": Regular}


def select(settings):
    return PLANS[settings.get("plan", "regular")]()
