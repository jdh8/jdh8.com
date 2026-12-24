"""Expected income of 10 locked tiles and 3 free tiles in one round, with Python 3.

A dynamic program over the free tiles kept and the suit tiles discarded so
far.  Income is in 1000 points.  Each turn is one draw of ours followed by
one discard from each of two opponents.

ponytail: flush wins only, tiles drawn independently and uniformly from 27
kinds, every win is taken, opponents discard every tile they draw, riichi is
one han for 1000 points with no ippatsu or ura, red fives in the wall are
ignored.  A wall-accurate Monte Carlo is the upgrade if any of these matter.
"""
from collections import defaultdict
from itertools import combinations_with_replacement
from multiprocessing import Pool

from hands import count, score

P = 1 / 27
TURNS = 28  # (108 - 14 dead wall - 3 * 3 dealt) / 3 players
FULL = list(combinations_with_replacement(range(1, 10), 3))
INDEX = {free: i for i, free in enumerate(FULL)}
PARTIAL = [free for n in range(3) for free in combinations_with_replacement(range(1, 10), n)]


def bit(tile):
    return 1 << (tile - 1)


def gain(free, tile):
    return tuple(sorted(free + (tile,)))


def midgame(job):
    locked, aka, furiten, riichi = job

    def rates(free, bonus):
        c = list(count(locked))
        for tile in free:
            c[tile] += 1
        c = tuple(c)
        mask, tsumo, per_draw, per_discard = 0, {}, 0., 0.
        for w in range(1, 10):
            ron = score(c, w, False, aka + bonus)
            if ron:
                mask |= bit(w)
                tsumo[w] = 2 * score(c, w, True, aka + bonus)[0]
                per_draw += tsumo[w] * P
                per_discard += 4 * ron[0] * P
        return mask, len(tsumo), per_draw, per_discard, tsumo

    info = [(rates(free, 0), rates(free, 1)) for free in FULL]
    # swaps[i][x]: (new index, bit of the discard) after drawing x with a full hand.
    swaps = [[None] + [sorted({(i, bit(x))} | {(INDEX[gain(free[:k] + free[k + 1:], x)], bit(free[k]))
                                               for k in range(3)}) for x in range(1, 10)]
             for i, free in enumerate(FULL)]

    def settle(i, discards, turns, later):
        """After our discard: (value, riichi declared, chance of a ron this turn)."""
        (mask, waits, draw, ron, _), (_, _, draw_r, ron_r, _) = info[i]
        if not waits:
            return later, False, 0.
        if furiten and mask & discards:
            ron = ron_r = 0.
        hit = waits * P if ron else 0.
        locked_in = (turns - 1) * (draw + 2 * ron)
        quiet = ron + hit * (ron + locked_in) + (1 - hit) * (ron + hit * locked_in + (1 - hit) * later)
        declare = -1 + 2 * ron_r + (turns - 1) * (draw_r + 2 * ron_r)
        if riichi == "at once" or (riichi == "best" and declare > quiet):
            return declare, True, 0.
        return quiet, False, 1 - (1 - hit) ** 2

    # values[t] = (full hands by index * 512 + discards, partial hands) with t turns left.
    values = [([0.] * (165 * 512), dict.fromkeys(PARTIAL, 0.))]
    for turns in range(1, TURNS + 1):
        full, partial = values[-1]
        settled = [settle(i, d, turns, full[i * 512 + d])[0] for i in range(165) for d in range(512)]
        new_full = [0.] * (165 * 512)
        for i in range(165):
            mask, _, draw, ron_rate, tsumo = info[i][0]
            for d in range(512):
                ron = 0. if furiten and mask & d else ron_rate
                value = 18 * P * settled[i * 512 + d]
                for x in range(1, 10):
                    if x in tsumo:
                        value += P * (tsumo[x] + 2 * ron + (turns - 1) * (draw + 2 * ron))
                    else:
                        value += P * max(settled[j * 512 + (d | b)] for j, b in swaps[i][x])
                new_full[i * 512 + d] = value
        new_partial = {}
        for free in PARTIAL:
            value = 18 * P * partial[free]
            for x in range(1, 10):
                more = gain(free, x)
                value += P * (settled[INDEX[more] * 512] if len(more) == 3 else partial[more])
            new_partial[free] = value
        values.append((new_full, new_partial))

    # Follow the optimal policy forward for the statistics.
    partial, full = {(): 1.}, defaultdict(float)

    def step(partial):
        """One random tile for every partial hand; suit tiles are always kept."""
        after = defaultdict(float)
        for free, q in partial.items():
            after[free] += q * 18 * P
            for x in range(1, 10):
                more = gain(free, x)
                if len(more) == 3:
                    full[INDEX[more], 0] += q * P
                else:
                    after[more] += q * P
        return after

    for _ in range(3):
        partial = step(partial)
    best_full, best_partial = values[-1]
    income = (sum(q * best_partial[free] for free, q in partial.items())
              + sum(q * best_full[i * 512 + d] for (i, d), q in full.items()))

    fixed = stuck = waits = declared = when = 0.
    tenpai = []
    for turns in range(TURNS, 0, -1):
        later = values[turns - 1][0]

        def fix(i, d, q, by_riichi=False):
            nonlocal fixed, stuck, waits, declared, when
            fixed += q
            stuck += q * bool(info[i][0][0] & d)
            waits += q * info[i][0][1]
            declared += q * by_riichi
            when += q * (TURNS - turns + 1)

        drawn, full = full, defaultdict(float)
        partial = step(partial)
        for (i, d), q in drawn.items():
            full[i, d] += q * 18 * P
            for x in range(1, 10):
                if x in info[i][0][4]:
                    fix(i, d, q * P)
                else:
                    j, b = max(swaps[i][x], key=lambda o: settle(o[0], d | o[1], turns, later[o[0] * 512 + (d | o[1])])[0])
                    full[j, d | b] += q * P
        discarded, full = full, defaultdict(float)
        for (i, d), q in discarded.items():
            _, by_riichi, hit = settle(i, d, turns, later[i * 512 + d])
            if by_riichi:
                fix(i, d, q, True)
            else:
                fix(i, d, q * hit)
                full[i, d] += q * (1 - hit)
        tenpai.append(fixed + sum(q for (i, _), q in full.items() if info[i][0][1]))

    return dict(job=job, income=income, tenpai=tenpai, turn=when / fixed, waits=waits / fixed,
                furiten=stuck / fixed, riichi=declared / fixed)


def report(result):
    locked, aka, furiten, riichi = result["job"]
    tenpai = result["tenpai"]
    return (f"{locked} aka={aka} furiten={'on' if furiten else 'off':3} riichi={riichi:7}  "
            f"income {result['income']:5.1f}  tenpai by turn 5/10 {tenpai[4]:.0%}/{tenpai[9]:.0%}  "
            f"fixed on turn {result['turn']:.1f} with {result['waits']:.2f} waits  "
            f"furiten {result['furiten']:.0%}  riichi {result['riichi']:.0%}")


if __name__ == "__main__":
    jobs = [(hand, aka, furiten, riichi)
            for hand, aka in [("3344556677", 2), ("3344556677", 1), ("2223456777", 1)]
            for furiten, riichi in [(False, "never"), (True, "never"), (True, "best"), (True, "at once")]]
    with Pool() as pool:
        for result in pool.imap(midgame, jobs):
            print(report(result), flush=True)
