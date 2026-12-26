"""Reproduce the comparisons and check the two CSV files with Python 3."""

from csv import reader
from itertools import product
from pathlib import Path

HANDS = "PSZK"
GHOSTS = HANDS + "pszGxy"
SWAP = str.maketrans(GHOSTS, "SPZKspzGyx")
EQUAL = ("100/3",) * 3


def read(name):
    with Path(__file__).with_name(name).open() as stream:
        rows = reader(stream)
        assert next(rows) == ["humans", "me", "a", "b", "hand_a", "hand_b", *HANDS]
        result = {}
        for n, me, a, b, x, y, *values in rows:
            points = EQUAL if me == "100/3" else (int(me), int(a), int(b))
            key = (int(n), points, x, y)
            assert key not in result and len(values) == 4
            result[key] = tuple(map(float, values))
        return result


def average(data, humans, points, first, second):
    # Independent opponents. Each mapping holds relative hand frequencies.
    rates = [0.] * 4
    for x, y in product(first, second):
        for i, p in enumerate(data[humans, points, x, y]):
            rates[i] += first[x] * second[y] * p
    return tuple(p / (sum(first.values()) * sum(second.values())) for p in rates)


def threshold(data, suited):
    # Equal stacks. Hold the combined P/S share fixed and vary Z at K's expense.
    def difference(z):
        weights = dict(P=suited / 2, S=suited / 2, Z=z, K=1 - suited - z)
        p, s, _, k = average(data, 3, EQUAL, weights, weights)
        return k - (p + s) / 2

    lo, hi = 0, 1 - suited
    if difference(lo) > 0 or difference(hi) < 0:
        return None
    for _ in range(40):
        mid = (lo + hi) / 2
        if difference(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def verify(data, extended):
    assert len(data) == 172 * 16 + 190 * 40 and len(extended) == 190 * 40
    vacancies = []
    for (n, points, x, y), rates in data.items():
        me, a, b = points
        if y != "G":
            reverse = data[n, points, x.translate(SWAP), y.translate(SWAP)]
            assert reverse == (rates[1], rates[0], *rates[2:])
        if n == 3:
            assert rates == data[n, (me, b, a), y, x]
        for i, (hand, w) in enumerate(zip(HANDS, rates)):
            assert 0 <= w <= 100
            other = data[n, (a, me, b), hand, y][HANDS.index(x)]
            if n == 3:
                third = data[n, (b, me, a), hand, x][HANDS.index(y)]
                assert abs(100 - w - other - third) < .00002
            else:
                assert 0 <= extended[n, points, x, y][i] <= w
                missing = round(100 - w - other, 5)
                assert missing >= 0
                vacancies.append((missing, points, hand, x, y))
    print("Max simultaneous bust (%)", max(vacancies))


if __name__ == "__main__":
    data = read("rates.csv")
    verify(data, read("to-end.csv"))
    for n in range(0, 51, 10):
        print(f"P+S {n}%  Z {threshold(data, n / 100):.1%}")
    uniform = dict.fromkeys(HANDS, 1)
    for weights in (uniform, dict(P=5, S=5, Z=60, K=30)):
        print(EQUAL, weights, average(data, 3, EQUAL, weights, weights))
    for me in (10, 45):
        stack = me, 90 - me, 10
        print(stack, average(data, 2, stack, uniform, dict.fromkeys(GHOSTS, 1)))
    for ghosts in ("G", GHOSTS.replace("G", ""), GHOSTS):
        p, s, _, _ = average(data, 2, (45, 45, 10), {"K": 1}, dict.fromkeys(ghosts, 1))
        print("45/45 vs K", ghosts, "P - S (pp)", round(p - s, 6))
    for me in (20, 30, 40, 50):
        cutoffs = [points[2] for (n, points, x, y), r in data.items()
                   if (n, x, y) == (3, "Z", "K") and points[0] == me and r[3] > max(r[:3])]
        print("Z+K, me, max K", me, max(cutoffs))
    for n, a, b, lo, hi in [(3, "Z", "S", 5, 25), (3, "Z", "S", 35, 90),
                             (3, "Z", "Z", 0, 100), (2, "Z", GHOSTS, 0, 100)]:
        margins = [r[3] - max(r[:3]) for (m, points, x, y), r in data.items()
                   if m == n and x == a and y in b
                   and lo <= (100 / 3 if points == EQUAL else points[1]) <= hi]
        print(n, a, b, lo, hi, "K wins", sum(x > 0 for x in margins), "/", len(margins),
              "min margin", round(min(margins), 5))
