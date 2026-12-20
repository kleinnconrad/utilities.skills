---
name: drawing-samples-for-modeling
description: Determines how many rows are needed and draws a reproducible random sample from a table for statistics or modelling. Covers Cochran's formula with finite population correction, sample size for a logistic regression, power for comparing two groups, simple random, stratified and cluster samples, keeping rare events, weights and intercept correction, and exact-size sampling in pandas, Spark, Databricks and SQL. Use whenever someone asks how large a sample must be, wants a subset of a big table, writes LIMIT 10000 or df.sample() to get a sample, has too many rows or too few events for a model, or asks whether a sample is representative, even if they only say "take some rows". For fitting and validating the model itself use building-logistic-regression-models.
license: MIT
compatibility: The scripts need Python 3.12 or newer. draw_sample.py also needs pandas, numpy and pyarrow.
---

# Drawing samples for modeling

Two things go wrong with samples: the size answers another question than the one asked, and the rows are not random. The
first rows of a table (`LIMIT 10000`) are the oldest, the newest or the ones of one file, never a sample.

## First: which question?

The formulas are not interchangeable. Cochran's formula is the best known and the most misused: 385 rows estimate one share
within 5 percentage points, but they say nothing about a model or an A/B test.

| Question | Method | Command |
|:---|:---|:---|
| How large is the share of X in this table? | Cochran | `sample_size.py proportion --error 0.05 --population 1000` |
| How many rows does my logistic regression need? | Events, parameters and expected strength | `sample_size.py model --event-rate 0.05 --parameters 12 --auc 0.70` |
| Do two groups differ? | Power calculation | `sample_size.py compare --base 0.10 --other 0.12` |
| The table is just too big to work with | As many rows as are convenient, at least the model size | `draw_sample.py` |

If the user names a method that does not fit the question, say so and calculate the right one next to it.

Ask also: do you need a sample at all? A logistic regression on a few million rows takes minutes. Sampling saves time
downstream, but it costs accuracy, and drawing it reads the whole table anyway. With several rows per entity, count after
the reduction to one row each.

If you cannot ask, state your assumptions (share of rows or of customers? what does the flag mean?) and what changes if
they are wrong.

## Then: what is a row?

If one customer has several rows, the customers are the population. Draw customers with all their rows (`--group`), or
reduce the table to one row per customer (`--one-row-per customer_id --time month`). A random sample of rows splits
customers over training and test and makes the sample look larger than it is.

One row per customer means one random month per customer, and the row is kept if there is one. Taking a random row of each
customer looks the same, but prefers customers with few rows, and those who defaulted or left have few.

Check what the flag means, because the two cases need opposite treatment:

- **It stays 1 in all months after the event:** keep only the rows up to the first event. Otherwise the model learns to recognize
  customers whose default is already known.
- **It looks ahead (default within the next 12 months):** it is 1 in the months before the event. Keep all of these rows, and drop only
  the months after the event itself. Cutting at the first 1 would remove most of the events.

## Then: draw

| Situation | Method |
|:---|:---|
| Default | Simple random sample, exact size: `--n` |
| Statements about small subgroups | Stratified: `--strata region`. Each subgroup needs its own sample size |
| Several rows per entity | For a description or a check: entities with all their rows, `--group customer_id`. For a model: one row per entity, `--one-row-per customer_id` |
| Events below about 5 % | All events and 3 to 5 non-events each: `--keep-events target --ratio 4` |
| Data with dates, for a model | Choose the period first. Never sample training and test from the same mixed period |

For a model on a table with one row per customer and month, combine them in this order: training period, one row per
customer, then all events with a few non-events. Draw the test separately: later months after a gap as long as the outcome
takes, other customers, original event rate. Leave out the newest months, whose outcome is not complete yet. If the table is too
short for training, gap and test, use an outcome with a shorter horizon, or test on other customers only and say that the test over
time is missing.

```
python "${CLAUDE_SKILL_DIR}/scripts/draw_sample.py" table.csv --n 385 --seed 42 --out sample.csv
```

If a package is missing, tell the user which one and point to the README of the plugin. Do not install anything without asking.

`${CLAUDE_SKILL_DIR}` is the folder of this skill. The script writes the weights, a record of the method and compares the
sample with the source. For Spark, Delta tables and SQL read [references/drawing.md](references/drawing.md) and use
`assets/spark_sampling.py`, which has a function for each method: `sample()` and `TABLESAMPLE` do not return an exact size.

Formulas, worked examples and the effect of clusters: [references/sample-size.md](references/sample-size.md).

## Rare events: correct afterwards

A sample with all events and few non-events changes the event rate. The ranking and the coefficients of a logistic
regression stay right, the intercept does not: the model predicts far too high probabilities. Either add the correction to
the intercept that the script prints, log(share of the non-events kept), or fit with `sample_weight`, but never both. Test on
data with the original event rate. The minimum size follows from the number of events, not from the rows of the sample. Take about 1.5 times the
minimum number of events (twice, if the expected AUC is 0.80), because the non-events that were left out carry some information too.

## Report

- Question, formula and inputs, with the reason for the expected share or AUC
- Size, method, seed, date and version of the source table
- What the result is valid for, and which subgroups are too small
- For a kept sample: where it is stored. The seed alone does not reproduce it if the table changes
