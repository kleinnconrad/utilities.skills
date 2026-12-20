# Case study: two designs for the same question

Source: the project ml.prediction.stocks. Question: which of about 400 German stocks gain at least 10 % within the next
126 trading days? Both designs use logistic regression on the same prices.

| | First design | Second design |
|:---|:---|:---|
| Models | One per stock, about 420 | One for all stocks |
| Training data per model | About 2,400 daily rows, but only about 20 independent six-month outcomes | About 38,000 month-end rows |
| Variables | 12 chosen from 300 to 400 by ANOVA and stepwise selection | 10 fixed in advance, as ranks within each date |
| AUC in training | 0.97 | 0.56 to 0.57 |
| AUC on new data | 0.51 | 0.56 (95 % interval 0.545 to 0.575) |

## Why the first design failed

- **Overlapping outcomes.** Two neighbouring days share almost the whole six-month outcome. The F-test counted each row as
  independent: 78 % of the variables were "significant" on real data, and 76 % on variables without any information.
- **Too many parameters.** 12 coefficients from 300 candidates on about 6 independent gains per model.
- **Selection graded itself.** The stepwise search kept the best of about 400 combinations on a noisy inner test. Its inner
  accuracy was 0.34 above a random choice, and nothing of that was left on new data.
- **Variables that act as a clock.** Macro series have the same value for all stocks on a day. They recognized the good
  months of the training period. Twelve plain calendar functions reached nearly the same training AUC (0.948).
- **Unstable output.** More than half of the selected stocks changed from one day to the next.

Repairs inside the design (stronger regularization, fewer variables, monthly rows) closed the gap between training and
test, but did not create skill. The problem was the question asked of too little data, not the settings.

**The tests that showed it:** variables shifted in time, so that they could not carry information, fitted just as well;
and a fair out-of-sample test with a gap between training and test.

## What worked

- **Pooling.** One rule for all stocks beat a rule per stock in every configuration. Adjustments per stock raised the
  training fit and lowered the result on new data.
- **The right comparison.** Variables as ranks within a date, and the AUC per date. The model is only asked which stock is
  better than the others on that day, not where the market goes.
- **A fixed, short list.** All 53 candidates without selection gave exactly the AUC of the 10 fixed ones. Honest stepwise
  selection gave 0.008 less, elastic net 0.004 more; neither can be told from zero.
- **A gate.** The validation is repeated on every run. If the lower end of the interval is not above 0.5, the model makes
  no selection that day.

## Why the AUC alone would have misled here too

0.56 sounds like a useless model. By score group, on 89 month-ends from 2019 to 2026:

| | Gained at least 10 % | Mean return over 126 days |
|:---|---:|---:|
| Top group of ten | 40.0 % | 10.0 % |
| All ranked stocks | 32.5 % | 3.9 % |
| Bottom group | 24.7 % | 1.6 % |

The chart also shows the limits: without 2020, the best year, the mean return of the top group falls from 10.0 to 5.7 %.
The median stock of the top group was only 0.5 points above the average: a few large winners make the mean.

## Limits that were written down

Only companies that still exist are in the data. The test years were used for many comparisons. Costs are assumptions.
The probabilities are not calibrated for a single date. Each of these can make the result look better than it is, and
saying so is part of the result.
