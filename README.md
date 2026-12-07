# Preflop Edge Trainer

A small preflop quiz for 6-max no-limit hold'em cash games. It only deals the
close hands, the ones on or right next to a line in the chart, so you never get
asked about aces or 72o.

Play it here: https://loganbolton.github.io/prechart_quiz/

To run it yourself, open `index.html` or serve the folder with
`python3 -m http.server`. There's no build step.

## How it works

Pick a stack depth (100bb or 200bb), a rake setting, and which spots to drill:

- **OPEN**: it's folded to you
- **3BET**: someone opened and you can fold, call or 3-bet
- **4BET**: you opened and got 3-bet

If the chart splits a hand 50/50, either action counts. When you miss, you see
the chart and then get the same hand back until you play it right. Hands you
miss also come up more often later.

## Where the ranges come from

Everything is from RangeConverter's free 6-max cash charts:

- [200bb](https://rangeconverter.com/articles/poker-charts-6-max-200bb-no-limit-texas-holdem)
- [100bb](https://rangeconverter.com/articles/poker-charts-6-max-100bb-no-limit-texas-holdem)
- [100bb small stakes](https://rangeconverter.com/articles/preflop-charts-6-max-100bb-small-stakes-no-limit-texas-holdem),
  solved for 5% rake with a 2.5bb cap. This is the HIGH rake setting.

They're solver charts with every hand rounded to 0, 50 or 100%. Opens are 2.5bb,
or 3bb from the small blind.

The charts are only published as PDFs of coloured grids, so I read them off the
images with a script instead of typing them in. `tools/extract_rc_charts.py`
reads each cell by colour, and `tools/build_ranges.py` turns that into
`ranges.js` and checks every chart against the totals printed in the PDF. Fold
frequencies come out within about 1.5 points for opens and 3-bet spots, and
within about 5 for 4-bet spots. The 4-bet gap is mostly rare 4-bets that round
down to zero in the published charts.

`ranges.js` is generated, so don't edit it by hand. Rebuild it with:

```bash
python3 tools/build_ranges.py
```

## What's missing

- Limped pots and ante games. No charts for those yet.
- 200bb at small-stakes rake. The only free 200bb set assumes a lower rake than
  micro stakes actually have.
- Early seats at 8-max. The source is 6-max, so with 8 seats you're never dealt
  UTG or UTG+1.
