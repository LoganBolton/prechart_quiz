# Preflop Trainer

A small preflop quiz for 6-max no-limit hold'em cash games. It only deals the
close hands, the ones on or right next to a line in the chart, so you never get
asked about aces or 72o.

Play it here: https://loganbolton.github.io/prechart_quiz/

To run it yourself, open `index.html` or serve the folder with
`python3 -m http.server`. There's no build step.

## Where the ranges come from

Everything is from RangeConverter's free 6-max cash charts:

- [200bb](https://rangeconverter.com/articles/poker-charts-6-max-200bb-no-limit-texas-holdem)
- [100bb](https://rangeconverter.com/articles/poker-charts-6-max-100bb-no-limit-texas-holdem)
- [100bb small stakes](https://rangeconverter.com/articles/preflop-charts-6-max-100bb-small-stakes-no-limit-texas-holdem),
  solved for 5% rake with a 2.5bb cap. This is the HIGH rake setting.

They're solver charts with every hand rounded to 0, 50 or 100%. Opens are 2.5bb,
or 3bb from the small blind.

## Tournaments

Settings → GAME → MTT switches to short-stack push/fold at an 8-seat table:
shove or fold when it's folded to you, call or fold when someone has shoved.
Everything is in big blinds: the box is what a player has left, the number by
their chips is what they've bet, and POT is all of it plus the big blind's 1bb
ante.

- **STACKS**: MIXED gives everyone a different stack. EVEN gives everyone 4, 6,
  8 or 10bb.
- **STAGE**: EARLY counts chips. BUBBLE (24 left, 23 paid) and FINAL (final
  table of 8) count prize money, using ICM.
- **YOU**: SHORT is 12bb or less, MID is 13 to 20, BIG is over 20.

These charts are solved in this repo by `tools/pushfold/`, not copied from
anywhere: exact all-in equities (every board dealt), then the push/fold
equilibrium at each table. Run heads-up, the solver matches HoldemResources'
published Nash table on all 43 hands I compared. I haven't found published
8-seat or ICM charts to compare the rest with.

The payouts are one made-up but ordinary structure (160 entries, 23 paid, 23%
to first). The solver leaves out small raises, flat calls and overcalls, so it
only deals shoves of 12bb or less. Deeper than that, shove-or-fold is the wrong
question. ICM also ignores that the blinds are about to go up.

## What's missing

- Limped pots and antes in cash games. No charts for those yet.
- 200bb at small-stakes rake. The only free 200bb set assumes a lower rake than
  micro stakes actually have.
- 8-max cash. There are no free 8-max cash charts, so cash is always six seats.
- Tournament raising and 3-bet shoving at 13 to 20bb. That needs a full solver,
  and I found no free 8-max charts that allow reuse.
