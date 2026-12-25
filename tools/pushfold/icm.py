"""ICM: what a set of chip stacks is worth in prize money (Malmuth-Harville).

Malmuth-Harville says the next player to "finish first" is drawn in proportion
to chips, then the next from those left, and so on. That is the order in which
independent exponential clocks ring when each runs at a rate equal to the
player's stack, so the chance of finishing k-th is a one-dimensional integral
and any number of players can be done quickly. exact() is the textbook
recursion, used to check it.
"""
from functools import lru_cache

import numpy as np

_X, _WT = np.polynomial.legendre.leggauss(400)
_U, _WT = (_X + 1) / 2, _WT / 2      # nodes on (0, 1)


def icm(stacks, payouts):
    """Prize share per player. payouts[k] goes to place k + 1. Players on zero
    chips are out and share the lowest places still open."""
    s = np.asarray(stacks, float)
    n = len(s)
    pay = np.zeros(n)
    pay[:min(n, len(payouts))] = payouts[:n]
    out = np.zeros(n)
    alive = np.flatnonzero(s > 1e-9)
    if len(alive) < n:
        out[s <= 1e-9] = pay[len(alive):].mean()
    a = s[alive] / s[alive].sum() * len(alive)
    m = len(alive)
    # t = -c log u; c is set by the shortest stack, the slowest clock.
    c = max(4.0, 2 / a.min())
    up = _U[:, None] ** (c * a[None, :])             # chance each clock has not rung by t
    for i in range(m):
        poly = np.zeros((len(_U), m))                # poly[:, k]: k others have rung
        poly[:, 0] = 1
        for j in range(m):
            if j == i: continue
            q = up[:, j][:, None]
            nxt = poly * q
            nxt[:, 1:] += poly[:, :-1] * (1 - q)
            poly = nxt
        dens = c * a[i] * _U ** (c * a[i] - 1)       # clock i rings at t
        out[alive[i]] = (_WT * dens) @ (poly @ pay[:m])
    return out


def exact(stacks, payouts):
    n = len(stacks)
    pay = list(payouts) + [0] * n

    @lru_cache(None)
    def value(i, left, place):
        members = [k for k in range(n) if left >> k & 1]
        total = sum(stacks[k] for k in members)
        v = 0.0
        for k in members:
            p = stacks[k] / total
            v += p * (pay[place] if k == i else value(i, left & ~(1 << k), place + 1))
        return v
    return np.array([value(i, (1 << n) - 1, 0) for i in range(n)])


if __name__ == "__main__":
    print("50/30/20 paying 50/30/20:", icm([50, 30, 20], [50, 30, 20]).round(3))
    rng = np.random.default_rng(1)
    worst = 0
    for _ in range(30):
        st = rng.integers(1, 60, 8).tolist()
        pay = sorted(rng.random(8) * 30, reverse=True)
        worst = max(worst, np.abs(icm(st, pay) - exact(tuple(st), pay)).max())
    print("largest gap from the exact recursion, 30 random 8-player tables: %.2e" % worst)
