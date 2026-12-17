def charge(grams, interval, cents):
    return ((grams + interval - 1) // interval) * cents
