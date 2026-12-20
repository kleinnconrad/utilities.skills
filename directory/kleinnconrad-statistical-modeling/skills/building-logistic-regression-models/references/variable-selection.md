# Variable selection

## Default: choose before fitting

List the variables that experts or earlier studies name, one or two per idea, and keep them together with L2
regularization. 5 to 15 are enough for most questions. If two variables measure the same thing, take the one that is
easier to get in production.

Regularization does most of what selection promises. Fix its strength beforehand (C = 1, or 0.1 with many variables; from scikit-learn 1.10 on the parameter is `alpha` = 1 / C).
If you want to try several, do it inside the training rows of each split, not on the test period.

## Why stepwise selection disappoints

Forward, backward and stepwise selection keep what fits the training rows best, including chance. P-values and the AIC
after the search no longer mean what they say, because they ignore all the variables that were tried. Typical signs:

- the selected set changes from year to year (in the stock project two years in a row shared 25 to 47 % of the variables);
- the search adds one or two variables even to pure noise;
- the result is good inside the search and average on new data.

If the user wants selection, do not refuse it. Do it inside each training period and compare it with the fixed list.

| Method | Use |
|:---|:---|
| Fixed list with L2 | Default |
| L1 (LASSO) or elastic net | Many plausible candidates, a short model is wanted. Choose the penalty inside the training rows |
| Stepwise | Only if it is required by a rule or a habit, with the comparison below |
| ANOVA or single tests as a filter | Avoid. With dependent rows almost everything is significant |

For a logistic model use `LogisticRegressionCV` with an L1 penalty, not `LassoCV`: that one fits a linear regression to the 0/1
outcome.

## Comparing two variable sets fairly

1. Write down both procedures completely, with the list of candidates, before looking at results.
2. Run each procedure again inside every training period, so that the comparison contains its luck.
3. Score both on the same test rows. Take the difference per test date or block, and its interval.
4. Switch only if the gain is worth it and stable.

The rule used in the stock project for replacing the list in use. All points must hold:

- mean gain of at least 0.015 AUC;
- the interval of the gain lies above 0, with a level corrected for all comparisons made so far on the same data
  (0.05 divided by their number);
- a gain in at least 6 of 8 test years;
- the event rate in the top group is not lower than before;
- once there is data that did not exist when the rule was written, it must not contradict.

Four automatic procedures over 237 candidates were tested this way. None was ahead, so the list stayed.

Write down rejected attempts too. Whoever looks at the same test period again must know how often it was used.

## Explaining instead of predicting

If the question is "does X matter", a prediction model is the wrong tool. Choose the control variables by reasoning about
cause and effect, do not select by fit, and use unpenalized coefficients with intervals (`statsmodels` GLM, binomial,
clustered standard errors if an entity has several rows). An odds ratio is not a ratio of probabilities: at an event rate
of 30 %, an odds ratio of 2 means 46 %, not 60 %.
