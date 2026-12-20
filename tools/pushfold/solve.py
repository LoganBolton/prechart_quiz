"""Push/fold equilibrium for short-stacked tournament play (chip EV).

The game: the action folds to one player, who either shoves all in or folds.
Each player after them, in turn, either calls all in or folds; once someone
calls, everyone left folds (no overcalls). Everyone starts the hand with the
same stack. With a big-blind ante the big blind posts it, out of their stack,
and it is dead money.

That game is solved exactly here: fictitious play (each round every player
best-responds to the others' average strategy so far) until no one can gain
more than a tiny fraction of a big blind by changing their play. Card removal
between the shover and the caller is exact (tools/data/equity169.json);
between three or more players it is not modelled.

    python3 tools/pushfold/solve.py check     heads-up thresholds, for checking
    python3 tools/pushfold/solve.py build     writes tools/data/pushfold.json
"""
import json
import os
import sys
from multiprocessing import Pool

# The matrices are small: one thread each, and the spots solved side by side.
for _v in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
with open(os.path.join(DATA, "equity169.json")) as f:
    _E = json.load(f)
HANDS = _E["hands"]
EQ = np.array(_E["eq"])          # EQ[a, b]: a's share of the pot against b
W = np.array(_E["pairs"], float)  # combo pairs of a and b that share no card
COMBOS = np.array([6 if len(h) == 2 else 4 if h[2] == "s" else 12 for h in HANDS], float)

SEATS8 = ["UTG", "UTG1", "LJ", "HJ", "CO", "BTN", "SB", "BB"]


def subgame(seats, pusher, stack, ante, iters=4000):
    """Solve the spot where the action folds to `pusher` (an index into seats).

    Returns (push, calls, gain): push[a] is how often hand a shoves; calls[j][b]
    how often the j-th player after the pusher calls with b; gain is the most
    any player could still win, in bb, by switching to a best response.
    """
    n = len(seats)
    post = {"SB": 0.5, "BB": 1.0}
    live = [stack - ante if s == "BB" else stack for s in seats]   # chips that can go in
    blinds = [post.get(s, 0.0) for s in seats]
    callers = list(range(pusher + 1, n))
    dead_all = ante + sum(blinds[k] for k in range(n) if k != pusher)   # won when all fold
    m = [min(live[pusher], live[j]) for j in callers]                  # chips matched
    pot = [2 * mj + ante + sum(blinds[k] for k in range(n) if k not in (pusher, j)) for j, mj in zip(callers, m)]
    fold_p, fold_c = -blinds[pusher], [-blinds[j] for j in callers]
    rowsum = W.sum(1)
    WE = W * EQ
    M = [W * ((1 - EQ) * pk - mk) for pk, mk in zip(pot, m)]   # caller's net, weighted

    def push_ev(C):
        # EV of shoving each hand a against call strategies C, compared with folding.
        none = np.ones(169)
        ev = np.zeros(169)
        for c, mj, pj in zip(C, m, pot):
            wc = W @ c
            ev += none * ((WE @ c) * pj - wc * mj) / rowsum
            none = none * (1 - wc / rowsum)             # chance this player folds to a's shove
        ev += none * dead_all
        return ev - fold_p

    def call_ev(P, k):
        # EV for the k-th caller of calling each hand b against shoving range P, minus folding.
        num = P @ W
        val = P @ M[k]
        return np.where(num > 0, val / np.maximum(num, 1e-12), -np.inf) - fold_c[k]

    P = np.ones(169) * 0.5
    C = [np.ones(169) * 0.5 for _ in callers]
    for t in range(1, iters + 1):
        bp = (push_ev(C) > 0).astype(float)
        bc = [(call_ev(P, k) > 0).astype(float) for k in range(len(callers))]
        P += (bp - P) / (t + 1)
        C = [c + (b - c) / (t + 1) for c, b in zip(C, bc)]

    # How far from equilibrium: each player's gain from a best response, in bb per hand.
    pe = push_ev(C)
    gain = (np.maximum(pe, 0) - pe * P) @ COMBOS / COMBOS.sum()
    for k in range(len(callers)):
        ce = call_ev(P, k)
        reach = (W * P[:, None]).sum(0)                  # how often b faces the shove
        ce = np.where(np.isfinite(ce), ce, 0)
        g = ((np.maximum(ce, 0) - ce * C[k]) * reach).sum() / max(reach.sum(), 1e-12)
        gain = max(gain, g)
    return P, C, gain


def grade(freq):
    """Pure action, or a mix when the equilibrium plays the hand both ways."""
    return ["in" if f >= 0.75 else "mix" if f > 0.25 else "out" for f in freq]


def to_ranges(freq):
    g = grade(freq)
    return [h for h, x in zip(HANDS, g) if x == "in"], [h for h, x in zip(HANDS, g) if x == "mix"]


def pct(freq):
    return float(freq @ COMBOS / COMBOS.sum() * 100)


def _hu(s):
    return subgame(["SB", "BB"], 0, s, 0.0)


def _spot(job):
    ante, stack, i = job
    return subgame(SEATS8, i, stack, ante, iters=40000)


def check():
    """Heads-up, no ante: the largest stack (in 0.5bb steps up to 20bb) at which
    each hand still shoves / calls. Compare with any published heads-up
    push/fold Nash table."""
    stacks = [x / 2 for x in range(2, 41)]
    best_p, best_c = {}, {}
    with Pool(12) as pool:
        solved = pool.map(_hu, stacks)
    for s, (P, C, gain) in zip(stacks, solved):
        for h, f in zip(HANDS, P):
            if f >= 0.5: best_p[h] = s
        for h, f in zip(HANDS, C[0]):
            if f >= 0.5: best_c[h] = s
        print("stack %4.1f  push %5.1f%%  call %5.1f%%  gain %.4f" % (s, pct(P), pct(C[0]), gain), file=sys.stderr)
    return best_p, best_c


def build():
    jobs = [(ante, stack, i) for ante in (1.0, 0.0) for stack in (4, 6, 8, 10) for i in range(len(SEATS8) - 1)]
    with Pool(12) as pool:
        solved = dict(zip(jobs, pool.map(_spot, jobs)))
    out = []
    for ante in (1.0, 0.0):
        for stack in (4, 6, 8, 10):
            spots = []
            for i, hero in enumerate(SEATS8[:-1]):
                P, C, gain = solved[(ante, stack, i)]
                assert gain < 0.002, (stack, ante, hero, gain)
                shove, mix = to_ranges(P)
                spots.append({"type": "push", "hero": hero, "stack": stack, "ante": ante,
                              "shove": shove, "mix": mix, "pct": round(pct(P), 1), "gain": round(float(gain), 5)})
                for j, c in zip(SEATS8[i + 1:], C):
                    call, mix = to_ranges(c)
                    spots.append({"type": "vspush", "hero": j, "opener": hero, "stack": stack, "ante": ante,
                                  "call": call, "mix": mix, "pct": round(pct(c), 1)})
                print("ante %g  %2dbb  %-4s shoves %5.1f%%  (gain %.5f)" % (ante, stack, hero, pct(P), gain), file=sys.stderr)
            out.append({"stack": stack, "ante": ante, "spots": spots})
    with open(os.path.join(DATA, "pushfold.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        p, c = check()
        json.dump({"push": p, "call": c}, open(os.path.join(DATA, "pushfold-hu-check.json"), "w"), indent=1)
    else:
        build()
