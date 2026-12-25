"""Push/fold equilibria for tournament tables with uneven stacks, with or without ICM.

Same game as solve.py (shove or fold, call or fold, no overcalls), with two
changes: every seat has its own stack, and a result is worth whatever a utility
says it is: chips (early in a tournament) or ICM prize money (bubble, final
table). Under ICM a fold is not worth a fixed amount, because other players may
still bust, so fold values follow the rest of the hand: seats are solved from
the small blind backwards, and a caller's fold is valued over what the players
behind them do.

    python3 tools/pushfold/tables.py check    tests, see check()
    python3 tools/pushfold/tables.py even     writes tools/data/pushfold.json (even stacks)
    python3 tools/pushfold/tables.py build    writes tools/data/mtt-tables.json (uneven stacks)

Values are in big blinds. ICM money is scaled so that the whole prize pool still
to be won equals all the chips in play, which keeps the two comparable.
"""
import json
import os
import sys
from multiprocessing import Pool

from solve import COMBOS, DATA, EQ, HANDS, SEATS8, W, _E, np, pct, subgame, to_ranges
from icm import exact, icm

TIE = W * np.array(_E["tie"])
WIN = W * EQ - TIE / 2
ROW = W.sum(1)
FREQ = COMBOS / COMBOS.sum()
ANTE = 1.0
MAX_EFFECTIVE = 12     # deepest shove dealt, in bb: past this "shove or fold" is the wrong question
BIG = 12               # a stack above this counts as a big stack

# One tournament: 160 entries, 23 paid. Percent of the prize pool by place.
PAYOUTS = [23, 16, 11.6, 8.7, 6.8, 5.2, 4.1, 3.2] + [1.8] * 4 + [1.4] * 5 + [1.2] * 6
# Bubble: 24 players left on three tables. The 16 at the other two tables:
ELSEWHERE = [5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 20, 24, 28, 36]


def utility(stage, stacks):
    """Returns f(chips at this table) -> value to each of its players, in bb."""
    if stage == "early":
        return lambda s: np.asarray(s, float)
    others = ELSEWHERE if stage == "bubble" else []
    pay = np.array(PAYOUTS if stage == "bubble" else PAYOUTS[:len(stacks)], float)
    scale = (sum(stacks) + sum(others)) / pay.sum()
    return lambda s: icm(list(s) + others, pay)[:len(s)] * scale


def solve_table(stacks, U, ante=ANTE, iters=12000, blinds=(0.5, 1.0)):
    """Every shove spot at one table. stacks are in seat order, ending SB, BB.
    Returns a list, one per seat that can shove: (push, {caller: call}, gain)."""
    n = len(stacks)
    post = [0.0] * (n - 2) + list(blinds)
    live = [s - (ante if k == n - 1 else 0) for k, s in enumerate(stacks)]
    base = np.array([live[k] - post[k] for k in range(n)])   # everyone folds: chips behind
    total_dead = ante + sum(post)

    def steal(i):                 # i takes the blinds and ante
        s = base.copy(); s[i] += total_dead
        return U(s)

    def showdown(i, j):           # values when i wins, they split, j wins
        m = min(live[i], live[j])
        pot = 2 * m + total_dead - post[i] - post[j]
        out = []
        for share in (1, 0.5, 0):
            s = base.copy()
            s[i], s[j] = live[i] - m + pot * share, live[j] - m + pot * (1 - share)
            out.append(U(s))
        return out

    folded_to = steal(n - 1)      # value to everyone once the hand is folded to the next seat
    results = [None] * (n - 1)
    for i in range(n - 2, -1, -1):
        js = list(range(i + 1, n))
        won = steal(i)
        sd = [showdown(i, j) for j in js]
        uw, ut, ul = (np.array([x[r] for x in sd]) for r in range(3))   # [caller, player]
        fold_i = folded_to[i]

        def push_gain(C):
            wc, wi, ti = W @ C, WIN @ C, TIE @ C
            p = wc / ROW[:, None]
            none = np.cumprod(np.hstack([np.ones((169, 1)), 1 - p]), axis=1)
            net = (wi * uw[:, i] + ti * ut[:, i] + (wc - wi - ti) * ul[:, i]) / ROW[:, None]
            return (none[:, :-1] * net).sum(1) + none[:, -1] * won[i] - fold_i

        def after(P, C):
            """What each caller's call does to everyone, on average over range P."""
            den = P @ ROW
            wc, wi, ti = P @ W @ C / den, P @ WIN @ C / den, P @ TIE @ C / den
            return wc, wi[:, None] * uw + ti[:, None] * ut + (wc - wi - ti)[:, None] * ul

        def call_gain(P, C):
            pw, pwin, ptie = P @ W, P @ WIN, P @ TIE          # shover's results against each hand
            safe = np.maximum(pw, 1e-12)
            wc, val = after(P, C)
            G = np.zeros((169, len(js)))
            rest = won.copy()                                  # value once the players behind have folded
            for k in range(len(js) - 1, -1, -1):
                j = js[k]
                call = (pwin * uw[k, j] + ptie * ut[k, j] + (pw - pwin - ptie) * ul[k, j]) / safe
                G[:, k] = call - rest[j]
                rest = val[k] + (1 - wc[k]) * rest
            return G, rest

        P, C = np.full(169, 0.5), np.full((169, len(js)), 0.5)
        for t in range(1, iters + 1):
            bp = push_gain(C) > 0
            bc = call_gain(P, C)[0] > 0
            P += (bp - P) * 2 / (t + 2)       # later rounds weigh more: the start is noise
            C += (bc - C) * 2 / (t + 2)

        pg = push_gain(C)
        cg, rest = call_gain(P, C)
        gain = float((np.maximum(pg, 0) - pg * P) @ FREQ)
        face = P @ W / max((P @ W).sum(), 1e-12)
        gain = max([gain] + [float((np.maximum(cg[:, k], 0) - cg[:, k] * C[:, k]) @ face) for k in range(len(js))])
        results[i] = (P, {j: C[:, k] for k, j in enumerate(js)}, gain)
        q = float(P @ FREQ)
        folded_to = (1 - q) * folded_to + q * rest
    return results


def draw_tables(count, seed=8):
    """Late-tournament tables: mostly short and middling stacks, a few big ones."""
    rng = np.random.default_rng(seed)
    out = []
    while len(out) < count:
        t = []
        for _ in range(8):
            lo, hi = [(3, 7), (8, 12), (13, 20), (21, 45)][rng.choice(4, p=[0.27, 0.33, 0.2, 0.2])]
            t.append(int(rng.integers(lo, hi + 1)))
        if max(t) > 20 and sum(x <= BIG for x in t) >= 3 and t not in out:
            out.append(t)
    return out


def draw_big_stack_tables(count, seed=9):
    """A big stack in the cutoff, button or small blind with only short stacks behind."""
    rng = np.random.default_rng(seed)
    out = []
    while len(out) < count:
        t = draw_tables(1, int(rng.integers(1 << 30)))[0]
        i = 4 + len(out) % 3
        t[i] = int(rng.integers(22, 46))
        t[i + 1:] = [int(x) for x in rng.integers(4, BIG + 1, 7 - i)]
        out.append(t)
    return out


def check():
    # 1. Even stacks, chips: must agree with solve.py, which matches the published heads-up table.
    old = [subgame(SEATS8, i, 8, 1.0, iters=12000) for i in range(7)]
    new = solve_table([8] * 8, utility("early", None))
    for i, ((P, C, _), (P2, C2, g)) in enumerate(zip(old, new)):
        differ = [h for h, a, b in zip(HANDS, P, P2) if (a > .75) != (b > .75) and abs(a - b) > .3]
        for k, c in enumerate(C):
            differ += [h for h, a, b in zip(HANDS, c, C2[i + 1 + k]) if (a > .75) != (b > .75) and abs(a - b) > .3]
        print("even 8bb %-4s solve.py %.1f%%  here %.1f%%  gain %.5f  hands that differ: %s" % (SEATS8[i], pct(P), pct(P2), g, differ))
    # 2. Winner takes all: ICM value is then exactly chips, so ranges must not move.
    t = draw_tables(1)[0]
    chips = solve_table(t, utility("early", t))
    wta = solve_table(t, lambda s: icm(s, [1.0]) * sum(t))
    print("winner-take-all v chips on", t, ["%.1f/%.1f" % (pct(a[0]), pct(b[0])) for a, b in zip(chips, wta)])
    # 3. Heads-up with both places paid, ICM is chips again (scaled), whatever the payouts.
    a = solve_table([10, 11], utility("early", None))
    b = solve_table([10, 11], lambda s: exact(tuple(s), (65, 35)) if min(s) > 0 else icm(s, [65, 35]))
    print("heads-up, 65/35 v chips: %.1f/%.1f shove, %.1f/%.1f call" % (pct(a[0][0]), pct(b[0][0]), pct(a[0][1][1]), pct(b[0][1][1])))
    # 4. ICM should tighten calls.
    for stage in ("early", "bubble", "final"):
        r = solve_table(t, utility(stage, t))
        print("%-6s shoves %s   BB calls %s" % (stage, ["%.0f" % pct(x[0]) for x in r], ["%.0f" % pct(x[1][7]) for x in r]))


CODE = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"


def encode(freq):
    """169 hands in HANDS order, 0 fold / 1 both / 2 play, three to a character."""
    v = [2 if f >= 0.75 else 1 if f > 0.25 else 0 for f in freq] + [0, 0]
    return "".join(CODE[v[k] * 16 + v[k + 1] * 4 + v[k + 2]] for k in range(0, 169, 3))


def _job(job):
    stage, t = job
    return solve_table(t, utility(stage, t))


def build(count=48, big=24):
    """Tables already in mtt-tables.json are kept as they are; delete it to solve afresh."""
    path = os.path.join(DATA, "mtt-tables.json")
    done = {}
    if os.path.exists(path):
        done = {(g["stage"], tuple(g["stacks"])): g for g in json.load(open(path))["tables"]}
    tables = draw_tables(count) + draw_big_stack_tables(big)
    jobs = [(stage, t) for stage in ("early", "bubble", "final") for t in tables
            if (stage, tuple(t)) not in done]
    out, worst, dealt = list(done.values()), 0, {}
    with Pool(12) as pool:
        for (stage, t), res in zip(jobs, pool.imap(_job, jobs)):
            spots = []
            for i, (P, C, gain) in enumerate(res):
                live = [s - (ANTE if k == 7 else 0) for k, s in enumerate(t)]
                if min(live[i], max(live[i + 1:])) <= MAX_EFFECTIVE and 0.5 < pct(P) < 99.5:
                    spots.append(["push", i, None, encode(P)]); worst = max(worst, gain)
                if pct(P) < 1: continue                     # hero would never see this shove
                for j, c in C.items():
                    if min(live[i], live[j]) <= MAX_EFFECTIVE and 0.5 < pct(c) < 99.5:
                        spots.append(["vspush", j, i, encode(c)]); worst = max(worst, gain)
            out.append({"stage": stage, "stacks": t, "spots": spots})
    print("%d tables solved, largest gain from deviating: %.4fbb" % (len(jobs), worst))
    for g in out:
        for sp in g["spots"]:
            k = (g["stage"], "big" if g["stacks"][sp[1]] > BIG else "short", sp[0]); dealt[k] = dealt.get(k, 0) + 1
    for k in sorted(dealt): print(k, dealt[k])
    with open(path, "w") as f:
        json.dump({"hands": HANDS, "seats": SEATS8, "payouts": PAYOUTS, "tables": out}, f, separators=(",", ":"))


def _even(job):
    ante, stack = job
    return solve_table([stack] * 8, utility("early", None), ante=ante)


def build_even():
    """The even-stack charts (chips), in the format build_ranges.py reads."""
    jobs = [(ante, stack) for ante in (1.0, 0.0) for stack in (4, 6, 8, 10)]
    out = []
    with Pool(8) as pool:
        for (ante, stack), res in zip(jobs, pool.map(_even, jobs)):
            spots = []
            for i, (P, C, gain) in enumerate(res):
                assert gain < 0.0005, (ante, stack, i, gain)
                shove, mix = to_ranges(P)
                spots.append({"type": "push", "hero": SEATS8[i], "stack": stack, "ante": ante,
                              "shove": shove, "mix": mix, "pct": round(pct(P), 1), "gain": round(gain, 6)})
                for j, c in C.items():
                    call, mix = to_ranges(c)
                    spots.append({"type": "vspush", "hero": SEATS8[j], "opener": SEATS8[i], "stack": stack, "ante": ante,
                                  "call": call, "mix": mix, "pct": round(pct(c), 1)})
            out.append({"stack": stack, "ante": ante, "spots": spots})
    path = os.path.join(DATA, "pushfold.json")
    before = {(g["ante"], g["stack"], x["hero"], x.get("opener")): x for g in json.load(open(path)) for x in g["spots"]}
    moved = 0
    for g in out:
        for x in g["spots"]:
            b = before.get((g["ante"], g["stack"], x["hero"], x.get("opener")))
            key = "shove" if x["type"] == "push" else "call"
            moved += len((set(b[key]) ^ set(x[key])) | (set(b["mix"]) ^ set(x["mix"]))) if b else 0
    print("even stacks: %d hand cells changed since the last build" % moved)
    with open(path, "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build()
    elif sys.argv[1:] == ["even"]:
        build_even()
    else:
        check()
