# Calculations

The procedure behind the skill, with limits and tests. Write it as a script for the user's data and test it as described at the end.

## Contents
- [Audit](#audit)
- [Splits](#splits)
- [Steps inside each split](#steps-inside-each-split)
- [AUC and control](#auc-and-control)
- [Intervals](#intervals)
- [Uplift chart](#uplift-chart)
- [Comparison with a simple rule](#comparison-with-a-simple-rule)
- [Probabilities and cutoff](#probabilities-and-cutoff)
- [Final model](#final-model)
- [Testing your script](#testing-your-script)

## Audit

| Check | Blocking | Discuss |
|:---|:---|:---|
| Events of the rarer class per parameter (a category with k values has k - 1), in the whole table. If the first training period has fewer than 10, start the tests later | below 10 | below 20 |
| AUC of a single variable | 0.90 or more: it probably knows the outcome | |
| Constant variable | yes | |
| Same value for all rows of a date, if the model ranks within a date | yes: it only recognizes periods | |
| Outcome known before the date of the row | yes | |
| Duplicate rows, several rows per entity | | yes |
| Text column that changes within most entities although it should not (region, birth year) | | yes: ask. If you cannot, leave it out and say that the source should be checked |
| Event rate differs by more than 10 points between missing and filled values | | yes: find out when the value is written |
| Rows follow each other faster than the outcome takes | | yes: outcomes overlap, few independent periods |
| Event rate differs by more than half between years | | yes |
| Variance inflation factor above 10 (diagonal of the inverse correlation matrix) | | yes, only if coefficients are interpreted |

## Splits

Walk-forward: the last 3 to 8 blocks (years, quarters or months) are test blocks. For each of them:

- training rows: the outcome was known before the first date of the block, and the row itself is older than the block;
- test rows: all rows of the block;
- skip a block without training rows or with only one class in training, and say so.

## Steps inside each split

Fitted on the training rows only: limits of the 1st and 99th percentile, median for missing values with a column that marks them, mean and standard
deviation, one column per category (categories with fewer than 20 rows together, one as reference), logistic regression with L2 regularization.

For ranking within a date: percentile rank of each variable among the rows of the same date minus 0.5, missing values 0. No clipping or scaling.

## AUC and control

- Collect the predictions of all test blocks. AUC over all of them, or with a ranking within dates the mean of the AUC per date (dates with at least 30 rows
  and both classes).
- Report the AUC in training next to it. A difference above 0.1 means overfitting.
- Control: shuffle the outcomes in the training rows (within each date if the model ranks within dates), fit again, 20 times. All results must lie around 0.5 and
  below the real AUC.

## Intervals

Bootstrap with 1,000 replications, 2.5th and 97.5th percentile. Draw what is independent:

| Data | Unit that is drawn with replacement |
|:---|:---|
| One row per entity | Rows |
| Several rows per entity | Entities with all their rows |
| Mean over dates with overlapping outcomes | Moving blocks of neighbouring dates, as many dates as the outcome takes |

## Uplift chart

1. Within each test block (or date), rank the rows by score and form 10 groups of equal size.
2. Event rate per group over all test blocks, the event rate of all rows as a dashed line.
3. Interval per group: in each bootstrap replication divide the rate of the group by the rate of all rows, then multiply the limits by the overall rate. This shows how sure the
   distance to the average is. The plain rate would mostly show how the average moves over time.
4. Top share (what the user can act on): event rate, lift = rate / overall rate with interval, share of all events caught.
5. Second panel: top share against all rows in each test block. Also give the lift without the best block.

Draw bars from zero, the top share in a darker tone, the value on each bar, and say that the data are out of sample.

If the uplift was chosen as the measure that decides: the lower end of the lift interval is above 1, and the top share is above the average in at least two thirds of the test blocks.

## Comparison with a simple rule

Take the same number of rows per block by one variable (for example the most support calls). If equal values lie
on the limit, use the mean event rate of these rows: a single random order is noisy. Compare the event rates and the interval of the
difference, drawn together. If the interval contains 0, say that the simple rule may be enough.

## Probabilities and cutoff

- Log loss against the log loss of the plain event rate of the training rows. Not better: the probabilities are useless.
- Calibration: logistic regression of the outcome on the logit of the prediction. Slope 1 is ideal, below 1 the predictions are too extreme.
- Cutoff from costs: cost of a false positive / (cost of a false positive + cost of a false negative).

## Final model

Fit the same steps on all rows with an outcome. Report odds ratios per standard deviation. Store the steps together with the model, otherwise new rows cannot be scored.
Score new rows only if the validation was passed.

## Testing your script

- **Noise** (without the audit, which would stop it): 240 rows in 8 blocks, 40 random variables, 30 % events at random, the last 4 blocks as test. Expected: AUC about 0.82 in training (0.77
  to 0.87) and about 0.49 out of sample (0.40 to 0.60). The gate must not be passed.
- **Leak:** a column made from the outcome. The audit must stop.
- **Weak signal:** 150 entities, 144 months, two standard normal variables, logit = ln(0.3 / 0.7) + swing of the month (normal, standard deviation 0.5) + 0.35 x the first variable. Test the last 5
  years one by one. Expected: mean AUC per month 0.596 (0.586 to 0.608), lift of the top 10 % 1.42 (1.34 to 1.48), coefficient of the second variable within 0.03 of zero.
