# Preflop Edge Trainer

A phone-friendly preflop quiz for 100bb and 200bb no-limit hold'em cash games. It only deals
hands that sit on or next to a boundary in the chart, so the obvious ones (AA, 72o)
never come up.

Open `index.html` in a browser, or serve the folder with `python3 -m http.server`.
There is no build step.

## Where the charts come from

Every range in the quiz comes from RangeConverter's free **6-max no-limit hold'em
cash** charts. Three of their chart sets are loaded, picked with the BB and RAKE
options in settings:

| BB | RAKE | Source article | Rake the solve assumes |
| --- | --- | --- | --- |
| 200 | LOW | [6-max 200bb](https://rangeconverter.com/articles/poker-charts-6-max-200bb-no-limit-texas-holdem) | the source's "500z" setting |
| 100 | LOW | [6-max 100bb](https://rangeconverter.com/articles/poker-charts-6-max-100bb-no-limit-texas-holdem) | the source's "500z" setting |
| 100 | HIGH | [6-max 100bb small stakes](https://rangeconverter.com/articles/preflop-charts-6-max-100bb-small-stakes-no-limit-texas-holdem) | 5% with a 2.5bb cap ("100z") |

Each article links a 13-page PDF of charts. There is no free 200bb high-rake set,
so RAKE is locked to LOW at 200.

The charts are solver output, published by RangeConverter in simplified form: each
hand is rounded to 0%, 50% or 100% for each action. All three sets share the same
bet sizes, give or take a few hundredths of a big blind:

| Setting | Value |
| --- | --- |
| Table | 6-max, no ante |
| Open size | 2.5bb, 3bb from the small blind |
| 3-bet size | 8.5bb in position, 10.9bb from SB, 11bb from BB (10bb BB vs SB) |
| 4-bet size | 23.6bb to 27bb depending on seats |

The quiz uses 35 charts from each set:

| Quiz | Charts | Situation |
| --- | --- | --- |
| OPEN | 5 | Folded to you: LJ, HJ, CO, BTN, SB |
| 3BET | 15 | One player opened and it is on you: fold, call or 3-bet |
| 4BET | 15 | You opened and one player 3-bet: fold, call or 4-bet |

The source labels the first two seats "UTG" and "MP". The quiz calls them LJ and HJ.

The high-rake set flat-calls opens far less than the low-rake sets: in position it
is mostly 3-bet or fold.

### Grading

A hand the chart plays one way has one right answer. A hand the chart splits
50/50 accepts either of its two actions.

After a miss the chart comes up, and then the same hand is dealt back until you
play it right. Only the first answer counts toward the streak.

## How the charts got into the app

The source is a PDF of coloured grids, not data, so the ranges are read off the
images by script rather than typed in.

1. `pdfimages -png` pulls the chart images out of the PDF.
2. `tools/extract_rc_charts.py` reads each of the 169 cells in every grid by colour
   (orange = raise, green = call, blue = fold) and writes the result to
   `tools/data/*.charts.json`.
3. `tools/build_ranges.py` rounds each cell to 0 / 50 / 100, checks every chart
   against the totals printed under it in the PDF, and writes `ranges.js`. The
   build fails if a chart is further off than the tolerance set in that file.

`ranges.js` is generated. To change a range, change the data or the build script
and run:

```bash
python3 tools/build_ranges.py
```

The PDFs and the extracted images are not kept in this repository. The JSON files
in `tools/data/` are (two per chart set), so the build runs without them.

## How well the charts match the source

The totals printed under each chart are the solver's exact numbers. The charts
are rounded to the nearest 50% per hand, so the two never agree exactly. The
table shows the largest gap in fold % between a chart as read and its printed
total, in percentage points:

| Chart set | OPEN and 3BET (20 charts) | 4BET (15 charts) |
| --- | --- | --- |
| 200bb, low rake | 1.5 | 3.8 |
| 100bb, low rake | 0.9 | 4.7 |
| 100bb, high rake | 1.2 | 3.9 |

The build prints the full comparison for every chart.

Two things to know about the 4BET charts:

- **Rare 4-bets are missing.** Where the solver 4-bets many hands a small fraction
  of the time, those round down to "never" in the published chart. It shows most
  against a 3-bet from a blind: at 200bb, LJ against a BB 3-bet is 4.2% 4-bets in
  the chart and 9.1% printed; at 100bb low rake, LJ against an SB 3-bet is 6.7%
  against 11.5%. The quiz matches the published chart, not the unrounded solve.
- **Small blind at 100bb low rake.** There the small blind mixes raises and limps
  heavily, and its opening chart and its facing-a-3-bet chart do not cover exactly
  the same hands. Five hands are left out of that one 4BET spot for that reason
  (K7o, 87o, 74s, 53s and 98s).

In the OPEN and 3BET charts the raise / call split can be further off than the
fold total where a seat mixes: the 200bb SB open is 3.9% limp in the chart and
7.2% printed.

As an outside check, the 200bb opening percentages are in line with ThinkGTO's
200bb figures (LJ 19.2%, HJ 23%, CO 29.8%, BTN 46.7% there; 18.1%, 22.5%, 30.2%,
46.6% here).

## Known limits

- **Rake.** Only the 100bb HIGH set is solved for small-stakes rake. The LOW sets,
  including the only 200bb one, assume a lower rake than micro-stakes games; higher
  rake generally means slightly tighter opens and fewer flat calls.
- **8 seats.** The source is 6-max only. At 8 seats the quiz reuses the same six
  seats (LJ through BB) and never deals you UTG or UTG+1.
- **Limped pots.** No charts yet, so the LIMPERS option is hidden. The two 100bb
  PDFs do include one "BB vs SB limp" chart, which the quiz does not use yet.
- **Ante games.** No charts yet, so the ANTE option is hidden.
