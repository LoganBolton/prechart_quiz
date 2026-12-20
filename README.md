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

Settings → GAME → MTT switches to short-stack push/fold for an 8-seat table:
shove or fold when it's folded to you, or call or fold facing a shove. Stacks
are 4, 6, 8 or 10bb, with a 1bb big-blind ante or none.

These charts aren't from anywhere else. They're solved in this repo by
`tools/pushfold/`: exact all-in equities for every hand matchup (every board
dealt), then the push/fold equilibrium for each seat. Run the same solver
heads-up and it matches HoldemResources' published heads-up Nash table on
every hand I checked.

What the model leaves out: everyone has the same stack, nobody overcalls once
someone has called, and it's chip EV, so it ignores pay jumps (bubbles, final
tables). Above about 10bb real solvers start mixing in small raises, which is
why it stops there.

## What's missing

- Limped pots and ante games. No charts for those yet.
- 200bb at small-stakes rake. The only free 200bb set assumes a lower rake than
  micro stakes actually have.
- 8-max. There are no free 8-max charts, so the table is always six seats.
