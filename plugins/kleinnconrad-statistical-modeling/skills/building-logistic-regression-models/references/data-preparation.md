# Data preparation

Order: split first, then prepare. `validate_logit.py` does the steps marked with * inside each split. In an own pipeline
put them into one object (`sklearn.pipeline.Pipeline`) that is fitted on the training rows.

| Step | Default | Notes |
|:---|:---|:---|
| Missing values * | Median, plus a column that marks the missing ones | Ask why a value is missing. `KNNImputer` needs several related columns; on a single column it only returns the mean |
| Extreme values * | Clip to the 1st and 99th percentile of the training rows | A logistic regression is linear in the logit, so one extreme value can turn the coefficient |
| Skewed amounts | `log1p` for income, usage, turnover | Do it before the split, it learns nothing. Not for negative values |
| Scaling * | Mean 0, standard deviation 1 | Needed for L1 and L2 regularization, and makes coefficients comparable |
| Categories * | One column each, rare ones together, one as reference | Fewer than about 20 rows: merge. Identifiers are not categories |
| Non-linear effects | Two to four groups, or a spline | Look at the event rate by decile of the variable first. Cut points come from the training rows or from knowledge, never from the outcome in the whole table |
| Interactions | Only with a reason stated beforehand | Every pair of 20 variables is 190 candidates |
| Yes/no sequences, such as activity in 6 months | Number of active months, months since the last one, trend | Reading the pattern as a binary number (101100 = 44) gives an arbitrary scale: a linear model cannot use it well. If the pattern itself matters, treat it as a category |
| Comparison within a date or market | Percentile rank within the date (`--ranks`) | Removes the common level, robust against extremes, uses only values of the same date |

## Is the value known at that moment?

The most expensive mistake. Check for each variable:

- **Written after the event:** cancellation reason, last contact, "status", a balance after the write-off.
- **Updated later:** master data show today's value, not the one at the date of the row. Use a history table.
- **Adjusted later:** stock prices are corrected for later splits. Ratios are safe, price levels are not.
- **Window reaches into the future:** "orders in the calendar month" for a row from the 10th.
- **Computed on all rows:** averages per group, target encoding, imputation, scaling.

Signs: one variable alone has an AUC above 0.9, the missing share differs strongly between events and non-events, the
result is far better than experts expect.

## Multicollinearity

Calculate the variance inflation factor with an intercept (`audit_data.py` does). Without one, `statsmodels`
`variance_inflation_factor` returns values that are far too high for variables whose mean is not zero. Above 10: the
prediction hardly suffers, but single coefficients and their signs cannot be interpreted. Drop one of the pair if the
model is meant to explain, or keep both with L2 regularization if it is meant to predict.

## Number of parameters

At least 10 events of the rarer class per parameter, better 20, counted in independent outcomes. All candidates that were
tried count, not only the ones that stayed. Exact figures: skill drawing-samples-for-modeling, `sample_size.py model`.

## Rare events

Do not balance the classes to "help" the model: the ranking hardly changes and the probabilities become wrong. Sampling
non-events to save computing time is fine if the intercept is corrected afterwards (skill drawing-samples-for-modeling).
Judge rare events with the uplift chart and the precision in the top group, not with accuracy.
