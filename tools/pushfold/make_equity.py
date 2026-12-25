"""Exact preflop all-in equity between every pair of the 169 starting hands.

    cc -O3 -o /tmp/equity tools/pushfold/equity.c
    python3 tools/pushfold/make_equity.py /tmp/equity

Writes tools/data/equity169.json:
    hands   the 169 hands in chart order (AA, AKs, AKo, ...)
    eq      eq[a][b] = share of the pot hand a wins against hand b, ties split,
            averaged over every pair of combos that share no card
    tie     tie[a][b] = how often they split the pot (ICM needs splits apart)
    pairs   pairs[a][b] = how many such combo pairs there are (the card-removal
            weight: 6 * 6 = 36 for AA v KK, 6 for AA v AA, 4 * 9 = 36 for AKs v AKo ...)

Every board is dealt; nothing is sampled. Combos of the first hand are all
alike up to a change of suits, so one fixed combo stands for each hand, and
matchups that are the same up to suits are dealt once.
"""
import itertools
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "equity169.json")
RANKS = "AKQJT98765432"            # chart order
RANK_OF = {c: 12 - i for i, c in enumerate(RANKS)}   # card rank, 0 = deuce


def hands():
    out = []
    for i, a in enumerate(RANKS):
        for j, b in enumerate(RANKS):
            if i == j: out.append(a + b)
            elif i < j: out.append(a + b + "s")
            else: out.append(b + a + "o")
    # chart order is row by row; keep one copy of each, in first-seen order
    seen, res = set(), []
    for h in out:
        if h not in seen: seen.add(h); res.append(h)
    return res


def combos(h):
    r1, r2 = RANK_OF[h[0]], RANK_OF[h[1]]
    out = []
    for s1 in range(4):
        for s2 in range(4):
            if len(h) == 2 and s2 <= s1: continue
            if len(h) == 3 and h[2] == "s" and s1 != s2: continue
            if len(h) == 3 and h[2] == "o" and s1 == s2: continue
            out.append((r1 * 4 + s1, r2 * 4 + s2))
    return out


PERMS = list(itertools.permutations(range(4)))


def canon(c1, c2, c3, c4):
    best = None
    for p in PERMS:
        f = lambda c: (c >> 2) * 4 + p[c & 3]
        x = tuple(sorted((f(c1), f(c2)), reverse=True)) + tuple(sorted((f(c3), f(c4)), reverse=True))
        if best is None or x < best: best = x
    return best


def main(binary):
    H = hands()
    assert len(H) == 169
    C = {h: combos(h) for h in H}
    assert sum(len(c) for c in C.values()) == 1326
    # For each a <= b: a's first combo against every b combo it does not touch.
    need, plan = set(), {}
    for ia, a in enumerate(H):
        x = C[a][0]
        for b in H[ia:]:
            items = [canon(*x, *y) for y in C[b] if not set(x) & set(y)]
            plan[(a, b)] = items
            need.update(items)
    need = sorted(need)
    print(len(need), "distinct matchups to deal", file=sys.stderr)

    procs = 12
    shards = [need[i::procs] for i in range(procs)]
    t = time.time()
    # Each process reads its share from a file and writes to one, so none of
    # them waits on a pipe the others are filling.
    tmp = tempfile.mkdtemp()
    ps = []
    for i, sh in enumerate(shards):
        with open(os.path.join(tmp, "in%d" % i), "w") as f:
            f.write("".join("%d %d %d %d\n" % m for m in sh))
        ps.append(subprocess.Popen([binary], stdin=open(os.path.join(tmp, "in%d" % i)),
                                   stdout=open(os.path.join(tmp, "out%d" % i), "w")))
    res = {}
    for i, p in enumerate(ps):
        p.wait()
        for line in open(os.path.join(tmp, "out%d" % i)):
            v = list(map(int, line.split()))
            res[tuple(v[:4])] = v[4:]
    print("dealt in %.0fs" % (time.time() - t), file=sys.stderr)
    assert len(res) == len(need)

    n = len(H)
    eq = [[0.0] * n for _ in range(n)]
    pairs = [[0] * n for _ in range(n)]
    ties = [[0.0] * n for _ in range(n)]
    for ia, a in enumerate(H):
        for ib in range(ia, n):
            b = H[ib]
            items = plan[(a, b)]
            w = t2 = t1 = 0
            for m in items:
                win, tie, lose = res[m]
                w += win + tie / 2; t1 += tie; t2 += win + tie + lose
            e = w / t2
            eq[ia][ib], eq[ib][ia] = e, 1 - e
            ties[ia][ib] = ties[ib][ia] = t1 / t2
            # combo pairs: a's every combo has the same count of compatible b combos
            cnt = len(C[a]) * len(items)
            pairs[ia][ib] = pairs[ib][ia] = cnt
    with open(OUT, "w") as f:
        json.dump({"hands": H, "eq": [[round(v, 6) for v in row] for row in eq],
                   "tie": [[round(v, 6) for v in row] for row in ties], "pairs": pairs}, f, separators=(",", ":"))
    print("wrote", os.path.relpath(OUT), file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1])
