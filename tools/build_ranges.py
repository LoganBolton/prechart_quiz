"""Build ranges.js from the frequencies read out of the RangeConverter charts.

Input, per source PDF listed in SOURCES below:
        tools/data/<id>.charts.json         opens and facing-an-open
        tools/data/<id>.vs3bet.charts.json  facing a 3-bet
        (both written by extract_rc_charts.py)
Output: ranges.js

Every chart is checked against the totals printed under it in the source PDF
(typed in below by hand). The charts are simplified to 0 / 50 / 100 % per hand
while the printed totals are the unrounded solver numbers, so they agree to
within a couple of points rather than exactly; the build fails beyond that.
The facing-a-3-bet charts agree less tightly: low-frequency 4-bets spread over
many hands round down to zero in the simplified chart.

Usage: python3 tools/build_ranges.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RANKS = "AKQJT98765432"
SEAT = {"UTG": "LJ", "MP": "HJ", "CO": "CO", "BTN": "BTN", "SB": "SB", "BB": "BB"}

# Where each chart sits in the PDF's images: (image, block, index, title). All
# three PDFs share this layout. The 100bb PDFs also carry a "BB vs SB Limp"
# chart (img-010, block 1, index 1) which the quiz does not use yet.
LAYOUT = [
    ("img-000.png", 0, 0, "UTG RFI"), ("img-000.png", 0, 1, "MP RFI"), ("img-000.png", 0, 2, "CO RFI"),
    ("img-000.png", 0, 3, "BTN RFI"), ("img-000.png", 1, 0, "SB RFI"),
    ("img-002.png", 0, 0, "MP vs UTG RFI"),
    ("img-004.png", 0, 0, "CO vs UTG RFI"), ("img-004.png", 0, 1, "CO vs MP RFI"),
    ("img-006.png", 0, 0, "BTN vs UTG RFI"), ("img-006.png", 0, 1, "BTN vs MP RFI"), ("img-006.png", 0, 2, "BTN vs CO RFI"),
    ("img-008.png", 0, 0, "SB vs UTG RFI"), ("img-008.png", 0, 1, "SB vs MP RFI"),
    ("img-008.png", 0, 2, "SB vs CO RFI"), ("img-008.png", 0, 3, "SB vs BTN RFI"),
    ("img-010.png", 0, 0, "BB vs UTG RFI"), ("img-010.png", 0, 1, "BB vs MP RFI"), ("img-010.png", 0, 2, "BB vs CO RFI"),
    ("img-010.png", 0, 3, "BB vs BTN RFI"), ("img-010.png", 1, 0, "BB vs SB RFI"),
]
LAYOUT_VS3BET = [
    ("v-000.png", 0, 0, "UTG vs MP 3bet"), ("v-000.png", 0, 1, "UTG vs CO 3bet"), ("v-000.png", 0, 2, "UTG vs BTN 3bet"),
    ("v-000.png", 0, 3, "UTG vs SB 3bet"), ("v-000.png", 1, 0, "UTG vs BB 3bet"),
    ("v-002.png", 0, 0, "MP vs CO 3bet"), ("v-002.png", 0, 1, "MP vs BTN 3bet"),
    ("v-002.png", 0, 2, "MP vs SB 3bet"), ("v-002.png", 0, 3, "MP vs BB 3bet"),
    ("v-004.png", 0, 0, "CO vs BTN 3bet"), ("v-004.png", 0, 1, "CO vs SB 3bet"), ("v-004.png", 0, 2, "CO vs BB 3bet"),
    ("v-006.png", 0, 0, "BTN vs SB 3bet"), ("v-006.png", 0, 1, "BTN vs BB 3bet"),
    ("v-008.png", 0, 0, "SB vs BB 3bet"),
]
UNUSED = {("img-010.png", 1, 1)}  # BB vs SB Limp

# One entry per source PDF. "printed" is typed in by hand from under each chart:
# title -> (fold %, call %, raise %, raise size).
SOURCES = [
    {
        "id": "rc-6max-200bb", "depthBb": 200, "rake": "low", "openSize": "2.5bb (SB 3bb)",
        "source": "https://rangeconverter.com/articles/poker-charts-6-max-200bb-no-limit-texas-holdem",
        "note": "RangeConverter free 6-max 200bb cash charts (500z rake), solver output simplified to "
                "0/50/100% per hand. Read from the chart PDF by tools/extract_rc_charts.py.",
        "printed": {
            "UTG RFI": (81.95, 0, 18.05, "2.5bb"), "MP RFI": (77.49, 0, 22.51, "2.5bb"), "CO RFI": (69.85, 0, 30.15, "2.5bb"),
            "BTN RFI": (53.37, 0, 46.63, "2.5bb"), "SB RFI": (53.65, 7.19, 39.16, "3.0bb"),
            "MP vs UTG RFI": (91.44, 0, 8.56, "8.5bb"),
            "CO vs UTG RFI": (90.63, 0, 9.37, "8.5bb"), "CO vs MP RFI": (89.1, 0, 10.9, "8.5bb"),
            "BTN vs UTG RFI": (87.0, 4.37, 8.63, "8.5bb"), "BTN vs MP RFI": (85.81, 2.85, 11.34, "8.5bb"),
            "BTN vs CO RFI": (83.64, 1.18, 15.19, "8.5bb"),
            "SB vs UTG RFI": (93.99, 0, 6.01, "10.9bb"), "SB vs MP RFI": (92.6, 0, 7.4, "10.9bb"),
            "SB vs CO RFI": (90.63, 0, 9.37, "10.9bb"), "SB vs BTN RFI": (86.44, 0, 13.56, "10.9bb"),
            "BB vs UTG RFI": (73.13, 22.4, 4.47, "11.05bb"), "BB vs MP RFI": (69.76, 24.47, 5.77, "11.05bb"),
            "BB vs CO RFI": (64.3, 27.71, 7.99, "11.05bb"), "BB vs BTN RFI": (50.15, 37.2, 12.64, "11.05bb"),
            "BB vs SB RFI": (42.19, 39.91, 17.89, "10.0bb"),
            "UTG vs MP 3bet": (58.08, 23.23, 18.69, "23.6bb"), "UTG vs CO 3bet": (54.99, 25.05, 19.96, "23.6bb"),
            "UTG vs BTN 3bet": (48.52, 32.11, 19.36, "23.8bb"), "UTG vs SB 3bet": (50.38, 36.79, 12.82, "25.05bb"),
            "UTG vs BB 3bet": (49.08, 41.8, 9.11, "25.0bb"),
            "MP vs CO 3bet": (56.69, 24.55, 18.75, "23.8bb"), "MP vs BTN 3bet": (51.82, 28.42, 19.75, "23.6bb"),
            "MP vs SB 3bet": (50.37, 37.09, 12.54, "25.05bb"), "MP vs BB 3bet": (49.76, 41.08, 9.14, "25.0bb"),
            "CO vs BTN 3bet": (53.56, 27.79, 18.65, "23.6bb"), "CO vs SB 3bet": (50.54, 37.83, 11.63, "25.05bb"),
            "CO vs BB 3bet": (50.72, 39.37, 9.91, "25.0bb"),
            "BTN vs SB 3bet": (52.29, 37.83, 9.88, "25.05bb"), "BTN vs BB 3bet": (53.14, 37.19, 9.66, "25.0bb"),
            "SB vs BB 3bet": (53.98, 27.02, 19.0, "27.05bb"),
        },
    },
    {
        "id": "rc-6max-100bb", "depthBb": 100, "rake": "low", "openSize": "2.5bb (SB 3bb)",
        "source": "https://rangeconverter.com/articles/poker-charts-6-max-100bb-no-limit-texas-holdem",
        "note": "RangeConverter free 6-max 100bb cash charts (500z rake), solver output simplified to "
                "0/50/100% per hand. Read from the chart PDF by tools/extract_rc_charts.py.",
        "printed": {
            "UTG RFI": (82.87, 0, 17.13, "2.5bb"), "MP RFI": (78.65, 0, 21.35, "2.5bb"), "CO RFI": (72.18, 0, 27.82, "2.5bb"),
            "BTN RFI": (58.46, 0, 41.54, "2.5bb"), "SB RFI": (43.32, 29.49, 27.2, "3.0bb"),
            "MP vs UTG RFI": (91.86, 0, 8.14, "8.5bb"),
            "CO vs UTG RFI": (91.45, 0, 8.55, "8.5bb"), "CO vs MP RFI": (90.1, 0, 9.9, "8.5bb"),
            "BTN vs UTG RFI": (85.78, 6.9, 7.32, "8.5bb"), "BTN vs MP RFI": (84.64, 6.52, 8.84, "8.5bb"),
            "BTN vs CO RFI": (82.84, 5.44, 11.72, "8.5bb"),
            "SB vs UTG RFI": (92.73, 0, 7.27, "10.9bb"), "SB vs MP RFI": (91.34, 0, 8.66, "10.9bb"),
            "SB vs CO RFI": (89.14, 0, 10.86, "10.9bb"), "SB vs BTN RFI": (85.01, 0, 14.99, "10.9bb"),
            "BB vs UTG RFI": (71.29, 22.9, 5.81, "11.0bb"), "BB vs MP RFI": (68.5, 23.91, 7.58, "11.0bb"),
            "BB vs CO RFI": (64.6, 25.66, 9.74, "11.0bb"), "BB vs BTN RFI": (52.3, 33.61, 14.09, "11.0bb"),
            "BB vs SB RFI": (37.95, 47.62, 14.43, "10.0bb"),
            "UTG vs MP 3bet": (63.08, 15.11, 21.81, "23.6bb"), "UTG vs CO 3bet": (62.41, 13.78, 23.8, "23.6bb"),
            "UTG vs BTN 3bet": (54.93, 23.17, 21.89, "23.8bb"), "UTG vs SB 3bet": (51.95, 36.56, 11.49, "25.0bb"),
            "UTG vs BB 3bet": (51.74, 38.69, 9.57, "25.0bb"),
            "MP vs CO 3bet": (63.32, 14.47, 22.2, "23.8bb"), "MP vs BTN 3bet": (57.63, 20.79, 21.59, "23.6bb"),
            "MP vs SB 3bet": (52.58, 36.31, 11.11, "25.0bb"), "MP vs BB 3bet": (51.36, 39.07, 9.58, "25.0bb"),
            "CO vs BTN 3bet": (58.98, 20.37, 20.64, "23.6bb"), "CO vs SB 3bet": (53.12, 35.76, 11.12, "25.0bb"),
            "CO vs BB 3bet": (52.08, 37.59, 10.3, "25.0bb"),
            "BTN vs SB 3bet": (52.35, 37.47, 10.17, "25.0bb"), "BTN vs BB 3bet": (52.12, 37.56, 10.32, "25.0bb"),
            "SB vs BB 3bet": (58.63, 24.69, 16.68, "26.0bb"),
        },
    },
    {
        "id": "rc-6max-100bb-hirake", "depthBb": 100, "rake": "high", "openSize": "2.5bb (SB 3bb)",
        "source": "https://rangeconverter.com/articles/preflop-charts-6-max-100bb-small-stakes-no-limit-texas-holdem",
        "note": "RangeConverter free 6-max 100bb small-stakes cash charts (100z: 5% rake, 2.5bb cap), solver output "
                "simplified to 0/50/100% per hand. Read from the chart PDF by tools/extract_rc_charts.py.",
        "printed": {
            "UTG RFI": (82.84, 0, 17.16, "2.5bb"), "MP RFI": (78.84, 0, 21.16, "2.5bb"), "CO RFI": (72.82, 0, 27.18, "2.5bb"),
            "BTN RFI": (59.05, 0, 40.95, "2.5bb"), "SB RFI": (50.47, 14.76, 34.77, "3.0bb"),
            "MP vs UTG RFI": (91.93, 0, 8.07, "8.48bb"),
            "CO vs UTG RFI": (91.53, 0, 8.47, "8.48bb"), "CO vs MP RFI": (89.99, 0, 10.01, "8.48bb"),
            "BTN vs UTG RFI": (88.47, 3.39, 8.14, "8.48bb"), "BTN vs MP RFI": (87.64, 2.29, 10.08, "8.48bb"),
            "BTN vs CO RFI": (85.69, 0.61, 13.7, "8.48bb"),
            "SB vs UTG RFI": (92.56, 0, 7.44, "10.9bb"), "SB vs MP RFI": (91.23, 0, 8.77, "10.9bb"),
            "SB vs CO RFI": (89.09, 0, 10.91, "10.9bb"), "SB vs BTN RFI": (84.76, 0, 15.24, "10.9bb"),
            "BB vs UTG RFI": (74.6, 19.27, 6.13, "11.03bb"), "BB vs MP RFI": (71.71, 20.72, 7.56, "11.03bb"),
            "BB vs CO RFI": (67.93, 22.61, 9.46, "11.03bb"), "BB vs BTN RFI": (59.03, 26.55, 14.42, "11.03bb"),
            "BB vs SB RFI": (43.94, 40.39, 15.67, "10.02bb"),
            "UTG vs MP 3bet": (68.23, 8.43, 23.34, "23.62bb"), "UTG vs CO 3bet": (67.82, 6.91, 25.29, "23.62bb"),
            "UTG vs BTN 3bet": (64.13, 10.06, 25.81, "23.8bb"), "UTG vs SB 3bet": (60.87, 23.55, 15.58, "25.04bb"),
            "UTG vs BB 3bet": (57.05, 30.62, 12.33, "25.01bb"),
            "MP vs CO 3bet": (69.85, 5.85, 24.31, "23.8bb"), "MP vs BTN 3bet": (67.69, 6.19, 26.12, "23.62bb"),
            "MP vs SB 3bet": (63.61, 19.48, 16.92, "25.04bb"), "MP vs BB 3bet": (57.64, 29.86, 12.5, "25.01bb"),
            "CO vs BTN 3bet": (69.79, 6.31, 23.9, "23.62bb"), "CO vs SB 3bet": (64.8, 18.52, 16.67, "25.04bb"),
            "CO vs BB 3bet": (59.06, 26.94, 14.0, "25.01bb"),
            "BTN vs SB 3bet": (62.75, 23.52, 13.73, "25.04bb"), "BTN vs BB 3bet": (58.27, 28.47, 13.26, "25.01bb"),
            "SB vs BB 3bet": (59.02, 21.98, 19.0, "27.06bb"),
        },
    },
]
FOLD_TOLERANCE = 2.5         # percentage points, opens and facing an open
FOLD_TOLERANCE_VS3BET = 6.0  # facing a 3-bet (rare 4-bets round away, see the docstring)


def combos(h):
    return 6 if len(h) == 2 else 4 if h[2] == "s" else 12


def order(h):
    return (RANKS.index(h[0]), RANKS.index(h[1]), h[2:] != "s")


def build(src):
    printed_all = src["printed"]
    raw = json.load(open(os.path.join(HERE, "data", src["id"] + ".charts.json")))
    by_key = {(c["image"], c["block"], c["index"]): c for c in raw}
    assert set(by_key) - UNUSED == {k[:3] for k in LAYOUT}, src["id"]
    spots = []
    opens, limps = {}, {}
    worst = [0.0, 0.0]
    print("\n%s\n%-16s %21s   %21s" % (src["id"], "chart", "read (fold/call/raise)", "printed"))
    for image, block, index, title in LAYOUT:
        printed, size = printed_all[title][:3], printed_all[title][3]
        hands = by_key[(image, block, index)]["hands"]
        assert len(hands) == 169
        groups = {"raise": [], "call": [], "rf": [], "rc": [], "cf": []}
        total = {"fold": 0.0, "call": 0.0, "raise": 0.0}
        for h, f in hands.items():
            q = {}
            for a in ("raise", "call", "fold"):
                r = round(f[a] * 2) / 2
                assert abs(f[a] - r) < 0.13, (title, h, f)  # every cell is 0, 50 or 100 %
                q[a] = r
                total[a] += combos(h) * r
            assert abs(sum(q.values()) - 1) < 1e-9, (title, h, f)
            if q["raise"] == 1:
                groups["raise"].append(h)
            elif q["call"] == 1:
                groups["call"].append(h)
            elif q["fold"] == 1:
                pass
            else:
                groups["".join(a[0] for a in ("raise", "call", "fold") if q[a] == 0.5)].append(h)
        pct = {a: v / 13.26 for a, v in total.items()}
        print("%-16s %6.2f %6.2f %6.2f   %6.2f %6.2f %6.2f" % ((title, pct["fold"], pct["call"], pct["raise"]) + printed))
        worst[0] = max(worst[0], abs(pct["fold"] - printed[0]))
        assert abs(pct["fold"] - printed[0]) <= FOLD_TOLERANCE, title
        words = title.split()
        hero = SEAT[words[0]]
        spot = {"id": ("rfi-" + hero) if words[1] == "RFI" else ("vs-" + SEAT[words[2]] + "-" + hero),
                "type": "rfi" if words[1] == "RFI" else "vsopen", "hero": hero}
        if spot["type"] == "vsopen":
            spot["opener"] = SEAT[words[2]]
        spot["size"] = size
        spot["chart"] = title
        ranges = {k: ",".join(sorted(v, key=order)) for k, v in groups.items() if v}
        spot["ranges"] = {"raise": ranges.get("raise", ""), "call": ranges.get("call", ""),
                          "mix": {k: ranges[k] for k in ("rf", "rc", "cf") if k in ranges}}
        spots.append(spot)
        if spot["type"] == "rfi":
            # How often each hand is opened from this seat: 1, 0.5 or 0.
            opens[hero] = {h: round(f["raise"] * 2) / 2 for h, f in hands.items()}
            limps[hero] = any(f["call"] > 0.25 for f in hands.values())

    raw3 = json.load(open(os.path.join(HERE, "data", src["id"] + ".vs3bet.charts.json")))
    by_key3 = {(c["image"], c["block"], c["index"]): c for c in raw3}
    assert set(by_key3) == {k[:3] for k in LAYOUT_VS3BET}, src["id"]
    for image, block, index, title in LAYOUT_VS3BET:
        printed, size = printed_all[title][:3], printed_all[title][3]
        hands = by_key3[(image, block, index)]["hands"]
        words = title.split()
        hero, villain = SEAT[words[0]], SEAT[words[2]]
        groups = {"raise": [], "call": [], "rf": [], "rc": [], "cf": [], "out": []}
        total = {"fold": 0.0, "call": 0.0, "raise": 0.0}
        weight_sum = 0.0
        stray, missing = [], []
        for h, f in hands.items():
            opened = opens[hero][h]
            # The bar height in a cell is how often the hand is opened (unrounded).
            # Hands the opening chart rounds down to "fold" still show a short bar;
            # they count towards the totals but are never dealt in the quiz.
            # A seat that also limps (SB) is the exception: its opening chart and
            # its facing-a-3-bet chart do not always cover the same hands, so only
            # hands that are raised in the first and present in the second are dealt.
            if opened and not f["weight"]:
                assert limps[hero], (title, h, f)
                missing.append(h)
            elif not opened and f["weight"] >= 0.3:
                assert limps[hero], (title, h, f)
                stray.append(h)
            if not f["weight"]:
                groups["out"].append(h)
                continue
            q = {}
            for a in ("raise", "call", "fold"):
                r = round(f[a] * 2) / 2
                assert abs(f[a] - r) < 0.13, (title, h, f)
                q[a] = r
                total[a] += combos(h) * f["weight"] * r
            assert abs(sum(q.values()) - 1) < 1e-9, (title, h, f)
            weight_sum += combos(h) * f["weight"]
            if not opened:
                groups["out"].append(h)
                continue
            if q["raise"] == 1:
                groups["raise"].append(h)
            elif q["call"] == 1:
                groups["call"].append(h)
            elif q["fold"] != 1:
                groups["".join(a[0] for a in ("raise", "call", "fold") if q[a] == 0.5)].append(h)
        pct = {a: 100 * v / weight_sum for a, v in total.items()}
        print("%-16s %6.2f %6.2f %6.2f   %6.2f %6.2f %6.2f" % ((title, pct["fold"], pct["call"], pct["raise"]) + printed))
        if stray:
            print("  not dealt, the opening chart does not raise them: " + " ".join(sorted(stray, key=order)))
        if missing:
            print("  not dealt, raised in the opening chart but absent here: " + " ".join(sorted(missing, key=order)))
        worst[1] = max(worst[1], abs(pct["fold"] - printed[0]))
        assert abs(pct["fold"] - printed[0]) <= FOLD_TOLERANCE_VS3BET, title
        ranges = {k: ",".join(sorted(v, key=order)) for k, v in groups.items() if v}
        spots.append({"id": "vs3-" + villain + "-" + hero, "type": "vs3bet", "hero": hero, "threebettor": villain,
                      "size": size, "chart": title,
                      "ranges": {"raise": ranges.get("raise", ""), "call": ranges.get("call", ""),
                                 "mix": {k: ranges[k] for k in ("rf", "rc", "cf") if k in ranges},
                                 "out": ranges.get("out", "")}})
    print("worst fold gap: %.2f (opens, facing an open), %.2f (facing a 3-bet)" % tuple(worst))
    return {"id": src["id"], "verified": True, "ante": False, "depthBb": src["depthBb"], "rake": src["rake"],
            "openSize": src["openSize"], "source": src["source"], "note": src["note"], "spots": spots}


def pushfold_sets():
    """Tournament push/fold sets, solved by tools/pushfold/tables.py (not read from a chart)."""
    path = os.path.join(HERE, "data", "pushfold.json")
    if not os.path.exists(path):
        return []
    out = []
    for g in json.load(open(path)):
        stack, ante = g["stack"], g["ante"]
        spots = []
        for sp in g["spots"]:
            if sp["type"] == "push":
                spot = {"id": "push-" + sp["hero"], "type": "push", "hero": sp["hero"],
                        "ranges": {"raise": ",".join(sp["shove"]), "call": "", "mix": {"rf": ",".join(sp["mix"])} if sp["mix"] else {}}}
            else:
                spot = {"id": "vspush-" + sp["opener"] + "-" + sp["hero"], "type": "vspush", "hero": sp["hero"], "opener": sp["opener"],
                        "ranges": {"raise": "", "call": ",".join(sp["call"]), "mix": {"cf": ",".join(sp["mix"])} if sp["mix"] else {}}}
            spots.append(spot)
        out.append({"id": "pf-8max-%dbb-%s" % (stack, "bbante" if ante else "noante"), "verified": True, "game": "mtt",
                    "seats": 8, "ante": bool(ante), "bbAnte": bool(ante), "depthBb": stack,
                    "source": "tools/pushfold/tables.py",
                    "note": "Push/fold Nash equilibrium, chip EV, solved in this repo: 8 seats, every stack %dbb, %s. "
                            "No overcalls; card removal exact between shover and caller. Hands played both ways "
                            "at equilibrium are 50/50." % (stack, "1bb big-blind ante" if ante else "no ante"),
                    "spots": spots})
    print("push/fold: %d sets" % len(out))
    return out


def write_mtt():
    """Uneven-stack tournament tables (tools/pushfold/tables.py) go in their own file."""
    path = os.path.join(HERE, "data", "mtt-tables.json")
    data = json.load(open(path))
    with open(os.path.join(ROOT, "mtt.js"), "w") as f:
        f.write("""// GENERATED by tools/build_ranges.py. Do not edit by hand.
//
// Tournament push/fold tables, 8 seats, every player on a different stack, with a
// 1bb big-blind ante. Solved in this repo by tools/pushfold/tables.py.
//   stage   early = chips only; bubble = 24 left, 23 paid (ICM); final = final table of 8 (ICM)
//   stacks  big blinds at the start of the hand, UTG first, big blind last
//   spots   [type, hero's seat, shover's seat, chart]; three hands to a character,
//           two bits each: 0 fold, 1 either, 2 shove / call, in the order of hands
window.MTT_TABLES = """ + json.dumps({k: data[k] for k in ("hands", "payouts", "tables")}, separators=(",", ":")) + ";\n")
    print("wrote mtt.js: %d tables, %d spots" % (len(data["tables"]), sum(len(t["spots"]) for t in data["tables"])))


def main():
    sets = [build(src) for src in SOURCES] + pushfold_sets()
    head = """// GENERATED by tools/build_ranges.py. Do not edit by hand.
//
// Range data for the quiz. Each set is one game format from one source:
// depthBb is the stack depth, rake is "low" or "high" (see each set's note).
// Spot types:
//   rfi     folded to hero         actions: fold / raise (call = open-limp where the chart has it)
//   vsopen  facing a single open   actions: fold / call / raise (3-bet), opener: seat that opened
//   vs3bet  hero opened, got 3-bet actions: fold / call / raise (4-bet), threebettor: seat that 3-bet
//           ranges.out lists hands hero never opens from that seat, so the spot cannot arise
//   push    tournament, folded to hero   actions: fold / raise (shove all in)
//   vspush  tournament, facing a shove   actions: fold / call (all in), opener: seat that shoved
// Sets with game "mtt" are 8-seat tournament push/fold solves (tools/pushfold).
// ranges.raise and ranges.call are hands played that way every time. ranges.mix
// holds the 50/50 hands: rf = raise or fold, rc = raise or call, cf = call or fold.
// Seats, 6-max: LJ HJ CO BTN SB BB (the source calls LJ "UTG" and HJ "MP").
(function (root) {
  'use strict';
  var sets = """
    tail = """;
  if (typeof module !== 'undefined' && module.exports) module.exports = sets;
  else root.RANGE_SETS = sets;
})(typeof window !== 'undefined' ? window : this);
"""
    with open(os.path.join(ROOT, "ranges.js"), "w") as f:
        f.write(head + json.dumps(sets, indent=1) + tail)
    write_mtt()
    print("\nwrote ranges.js: %s" % ", ".join("%s (%d spots)" % (x["id"], len(x["spots"])) for x in sets))


if __name__ == "__main__":
    main()
