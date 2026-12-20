# Validation

## Contents
- [Which split](#which-split)
- [Gap between training and test](#gap-between-training-and-test)
- [Uncertainty](#uncertainty)
- [Control with shuffled outcomes](#control-with-shuffled-outcomes)
- [Ranking within a date](#ranking-within-a-date)
- [Gate and monitoring](#gate-and-monitoring)

## Which split

| Data | Split | Options |
|:---|:---|:---|
| Dates exist, the model scores future cases | Walk-forward: train on the past, test on the next block, move on | `--time`, `--block Y`, `Q` or `M`, `--test-blocks` |
| No time, one row per entity | Cross-validation | `--folds 5` |
| No time, several rows per entity | Cross-validation by entity | `--group` |

Several test blocks are better than one. A single split on one date tells nothing about stability. A random split of data
with dates answers an easier question than the one that will be asked later.

A variable choice, a penalty or a shape that was found by trying belongs inside the training rows of each block. If it was
found on the whole table, the result is too good, even with a clean split afterwards.

## Gap between training and test

If the outcome takes time (churn within 90 days), a training row from the week before the test starts has an outcome that
lies in the test period. Remove training rows whose outcome was not yet known when the test starts. `--horizon 90` or
`--label-end column` does this. The same rule holds in production: the newest rows have no outcome yet.

Use calendar days for `--horizon`: 126 trading days are about 183 calendar days.

## Uncertainty

A value without an interval cannot be judged. Draw what is independent:

| Data | Draw | In the script |
|:---|:---|:---|
| One row per entity | Rows | Default |
| Several rows per entity | Entities | `--group` |
| Overlapping outcomes, or dates that share a common shock | Blocks of neighbouring dates, as long as the outcome | `--horizon` with `--time`, `--per-date` |

In the stock project 88 test months with about 370 stocks each carried the information of only 15 to 30 independent
observations. An interval over the 32,000 rows would have been many times too narrow.

Know what the test can detect. If differences below 0.015 AUC cannot be told from noise, a variant that is 0.005 better is
not better.

## Control with shuffled outcomes

`--permute 20` fits the same procedure on outcomes that were shuffled in the training rows. All AUCs should lie around 0.5
and below the real one. If the shuffled models are clearly above 0.5, the test leaks. If they reach the real value, there is no
skill. This is the cheapest protection against fooling yourself, so run it before presenting a result.

## Ranking within a date

Use `--per-date --ranks` when the question is "which of these cases today" (stocks, shops, machines, sales regions)
and not "is today a good day". A call list per quarter needs only the score groups formed within the quarter. Go further if the
level of the outcome or of the variables swings strongly between dates. Then:

- each date gives one AUC, and the mean over the dates is the result;
- a variable with the same value for all cases of a date is useless, and harmful in a search, because it recognizes periods;
- the probabilities are averages over good and bad periods and are not calibrated for one date.

## Gate and monitoring

Define before the first run which measure decides and what "good enough" means:

- **AUC decides:** the lower end of its 95 % interval lies above 0.5.
- **Uplift decides** (you act on the top): the lower end of the lift interval of the top share lies above 1, and the top share is
  above the average in at least two of three test periods.

Report the other one too. If the gate fails, do not use the
scores. For a model that runs regularly, repeat the validation with each refit and store the predictions with their
date: once their outcomes are known, they are the only test that nobody has tuned on.
