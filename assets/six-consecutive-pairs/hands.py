"""Waits and scores of single-suit hands in Purgatory Survival, with Python 3.

Values are in units of a = 1000 points: a ron pays 4a, a tsumo collects a from
each opponent still alive.  Tiles are digits 1 to 9; red fives only add han.
"""
import math
from functools import lru_cache
from itertools import product

KINDS = 27  # tile kinds in three-player mahjong, assumed equally likely


def count(hand):
    c = [0] * 10
    for tile in hand:
        c[int(tile)] += 1
    return tuple(c)


def melds(c, i=1):
    """Split c into melds: ("t", i) is a triplet, ("s", i) a run from i."""
    while i <= 9 and c[i] == 0:
        i += 1
    if i > 9:
        yield []
        return
    c = list(c)
    if c[i] >= 3:
        c[i] -= 3
        for rest in melds(c, i):
            yield [("t", i)] + rest
        c[i] += 3
    if i <= 7 and c[i + 1] and c[i + 2]:
        for k in range(3):
            c[i + k] -= 1
        for rest in melds(c, i):
            yield [("s", i)] + rest


def tier(han):
    """Flushes start at 6 han, so fu never matters."""
    return 3 if han < 8 else 4 if han < 11 else 6 if han < 13 else 8


@lru_cache(None)
def score(hand, win, tsumo, aka):
    """Best (a, han or yakuman name) of 13 tiles winning on `win`, else None.

    Up to 8 copies of a tile may appear because locked tiles are independent
    of the wall; seven pairs still needs seven distinct pairs.
    """
    c = list(hand)
    c[win] += 1
    best = None

    def put(a, tag):
        nonlocal best
        key = (a, tag if isinstance(tag, int) else 99)
        if best is None or key > (best[0], best[1] if isinstance(best[1], int) else 99):
            best = (a, tag)

    base = 6 + tsumo + aka + (c[1] == 0 and c[9] == 0)
    if all(c[i] >= n for i, n in zip(range(1, 10), (3, 1, 1, 1, 1, 1, 1, 1, 3))):
        pure = hand == count("1112345678999")
        put(16 if pure else 8, "pure nine gates" if pure else "nine gates")
    if sorted(c[1:]) == [0, 0, 2, 2, 2, 2, 2, 2, 2]:
        put(tier(base + 2), base + 2)
    for pair in range(1, 10):
        if c[pair] < 2:
            continue
        c[pair] -= 2
        for ms in melds(tuple(c)):
            triplets = [i for kind, i in ms if kind == "t"]
            runs = sorted(i for kind, i in ms if kind == "s")
            # Every group the winning tile may be counted in.
            spots = (["pair"] if pair == win else []) + [
                m for m in set(ms)
                if (m[0] == "t" and m[1] == win) or (m[0] == "s" and m[1] <= win <= m[1] + 2)]
            for spot in spots:
                concealed = len(triplets) - (not tsumo and spot != "pair" and spot[0] == "t")
                if concealed == 4:
                    put(16 if spot == "pair" else 8, "four concealed triplets")
                    continue
                han = base + 2 * (concealed == 3) + 2 * (len(triplets) == 4)
                if len(runs) == 4 and spot != "pair" and spot[0] == "s":
                    a = spot[1]  # pinfu needs a two-sided wait
                    han += (win == a and a <= 6) or (win == a + 2 and a >= 2)
                if len(runs) == 4 and runs[0] == runs[1] and runs[2] == runs[3]:
                    han += 3
                else:
                    han += len(runs) > len(set(runs))
                han += 2 * ({1, 4, 7} <= set(runs))
                han += 3 * (pair in (1, 9) and all(i in (1, 7) for i in runs)
                            and all(i in (1, 9) for i in triplets))
                put(tier(han), han)
        c[pair] += 2
    return best


def plus_one_han(result):
    return result[0] if isinstance(result[1], str) else tier(result[1] + 1)


def show(hand, aka):
    c = count(hand)
    rows = [(w, score(c, w, False, aka), score(c, w, True, aka)) for w in range(1, 10)]
    rows = [row for row in rows if row[1]]
    print(f"{hand} aka={aka}: {len(rows)} waits, ron sum {sum(r[0] for _, r, _ in rows)}a, "
          f"with one more han {sum(plus_one_han(r) for _, r, _ in rows)}a, "
          f"tsumo sum {sum(t[0] for _, _, t in rows)}a")
    print("    " + "  ".join(f"{w}:{r[1]}/{t[1]}" for w, r, t in rows) + "  (han on ron/tsumo)")


def collect(target):
    """Expected shop tiles seen before the target multiset has all appeared.

    Exact for independent uniform tiles by Poissonization: 27 times the
    integral of the probability that some kind is still short at time t.
    """
    need = [n for n in count(target) if n]

    def short(t):
        done = 1.
        for n in need:
            done *= 1 - math.exp(-t) * sum(t ** k / math.factorial(k) for k in range(n))
        return 1 - done

    h = 0.002
    return KINDS * h * sum(short(h * (i + 0.5)) for i in range(int(40 / h)))


def free_tiles(locked, aka):
    """Three random free tiles of the same suit on top of 10 locked tiles."""
    tenpai = waits = value = 0
    for free in product(range(1, 10), repeat=3):
        c = list(count(locked))
        for tile in free:
            c[tile] += 1
        results = [r for r in (score(tuple(c), w, False, aka) for w in range(1, 10)) if r]
        tenpai += bool(results)
        waits += len(results)
        value += sum(r[0] for r in results)
    print(f"{locked} aka={aka}: tenpai {tenpai / 729:.1%}, "
          f"{waits / tenpai:.2f} waits and ron sum {value / tenpai:.1f}a when tenpai")


if __name__ == "__main__":
    assert score(count("1112345678999"), 5, False, 0) == (16, "pure nine gates")
    assert score(count("2223344556677"), 2, False, 2) == (8, 13)   # flush 6, tanyao, pinfu, ryanpeikou 3, aka 2
    assert score(count("2233445566778"), 8, False, 0) == (6, 11)   # ryanpeikou beats seven pairs
    assert score(count("2223334445556"), 6, False, 0) == (16, "four concealed triplets")
    assert sum(bool(score(count("2345678444666"), w, False, 0)) for w in range(1, 10)) == 9

    print("Six consecutive pairs plus one tile")
    for tile in "123456789":
        show("".join(sorted("223344556677" + tile)), 2)
    show("2233445556677", 3)

    print("\nReference hands")
    for hand, aka in [("2345678444666", 1), ("3456678222777", 1), ("2344567333888", 1),
                      ("2344567333555", 4), ("1112345678999", 1)]:
        show(hand, aka)

    print("\nShop tiles seen until complete (6 tiles per refresh)")
    for hand in ["3344556677", "2223456777", "223344556677", "2223344556677",
                 "2345678444666", "3456678222777", "2345678111999"]:
        tiles = collect(hand)
        print(f"{hand:>13}: {tiles:5.1f} tiles, {tiles / 6:4.1f} refreshes")

    print("\nTen locked tiles with three free tiles of the same suit")
    for hand, aka in [("3344556677", 2), ("3344556677", 1), ("3344556677", 0),
                      ("2223456777", 1), ("2223456777", 0)]:
        free_tiles(hand, aka)
