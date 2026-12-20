---
name: building-logistic-regression-models
description: Builds and validates predictive models with logistic regression (binomial GLM) so that the result still holds on new data. Covers data audit and leakage, preprocessing, choice of variables, out-of-time validation, AUC with intervals, uplift and lift charts by score group, calibration, cutoffs and a final report. Use whenever someone wants to predict a yes/no outcome such as churn, response, default, purchase, failure or a stock rising, mentions logistic regression, GLM, scoring, propensity, stepwise or LASSO selection, ROC or KS, asks whether a model is any good, or wonders why a model works in training but not in reality, even if they do not name the method. For how many rows are needed or how to draw them, use drawing-samples-for-modeling.
license: MIT
compatibility: The scripts need Python 3.12 or newer with pandas, numpy, scikit-learn, matplotlib and pyarrow.
---

# Building logistic regression models

Fitting a logistic regression takes one line. The work is to find out whether it has learned something that is still
true tomorrow. In the project behind this skill, a first design with about 420 models, 300 candidate variables and
stepwise selection reached an AUC of 0.97 in training and 0.51 on new data: no skill at all, and it had been used for
months. One simple model with 10 fixed variables reached 0.56 in both, and that small edge was real. The reasons are in
[references/case-study.md](references/case-study.md); read it when someone proposes many variables, stepwise selection
or one model per entity.

## Principles

**Only the test counts.** Training figures show flexibility, not skill. Report results on rows the model has not seen,
from a later period if the model will be used on later cases.

**Everything that learns is fitted on the training rows only:** imputation values, clipping limits, means for scaling,
categories, variable selection, cutoff. Fitting one of them on the whole table lets the test rows leak into the model.

**Count outcomes, not rows.** Ten rows of one customer, or daily rows with a six-month outcome, are not ten
observations. Parameters and intervals have to respect that.

**Fix the choices before looking.** Outcome, variables, test period and the measure that decides. Looking for errors and
leaks in the whole table is fine. Choosing variables, shapes or settings by how they relate to the outcome in the test
period is not: each such look uses the test up a little.

**Say what the model is for.** To rank and act on the top, to give probabilities, or to explain a variable. The three
need different diagnostics.

## Workflow

```
- [ ] 1. Frame: outcome, moment of prediction, horizon, unit, action, share you can act on
- [ ] 2. Audit the data (audit_data.py)
- [ ] 3. Choose the variables before fitting
- [ ] 4. Validate out of sample (validate_logit.py)
- [ ] 5. Read the diagnostics: AUC, uplift chart, calibration, stability
- [ ] 6. Decide, report, define how it is monitored
```

1. **Frame.** Ask: what exactly is the event, and by when? At which moment is the prediction made, and what is known at
   that moment? What will be done with it, and for how many cases? A model for 10 % of the customers is judged on those
   10 %.
2. **Audit.** Run `audit_data.py` and solve every FAIL before fitting. Discuss each variable with a high AUC of its own:
   is it written before the outcome, or because of it? If you cannot ask, leave it out, show what it would change, and ask
   the user when it is filled in. Then run the audit again with the chosen variables only.
3. **Variables.** A short list with a reason for each beats a search. How to prepare them:
   [references/data-preparation.md](references/data-preparation.md). If the user wants automatic selection or asks
   whether another set is better: [references/variable-selection.md](references/variable-selection.md).
4. **Validate.** `--time` whenever there are dates, `--block` as long as the rhythm of the action (`Q` for a quarterly
   campaign; the default is a year), `--horizon` whenever the outcome takes time, `--group` whenever an entity has several
   rows. Name a simple rule to beat with `--baseline`, for example the variable that people use today. Details and special cases: [references/validation.md](references/validation.md).
5. **Diagnose.** Never stop at the AUC, see below.
6. **Report** with `assets/model_report.md`.

## Diagnostics: the AUC is not enough

Always look at the uplift chart too. `validate_logit.py --out` draws it: the event rate in ten groups from the highest
to the lowest score, against the average of all rows, and the same for each test period. Open the picture and describe
it.

The AUC averages over all cutoffs. It says little when:

- **it is low but real (about 0.55 to 0.65).** In the stock project 0.56 sounded worthless; the chart showed 40 % hits in
  the top group against 33 % overall and 25 % in the bottom group;
- **you only act on the top.** The AUC also rewards order among the cases you never touch;
- **events are rare.** An AUC of 0.80 can still mean that most of the selected cases are false alarms;
- **two models have nearly the same AUC.** They can differ where it matters.

How to read the chart:

| Pattern | Meaning |
|:---|:---|
| Steps down from group 1 to 10 | The score ranks over the whole range |
| Only group 1 stands out | Useful for a small action, if it is stable over the periods |
| High in the middle, not in group 1 | Wrong shape of a variable, or overfitting at the edge |
| Flat, all intervals cross the line | No skill, whatever the AUC says |
| Top above average in only some periods | Chance, or a relation that comes and goes. Look at the figure without the best period |

The chart does not replace the test. Use it on out-of-sample scores only, look at the intervals, and choose beforehand
which of the two decides (`--gate-on auc` or `--gate-on uplift`). Switching to the chart because the AUC was
disappointing is another search for a good result; confirm it on new data.

**Two meanings of uplift.** In this chart it is the event rate of a score group against the average, also called lift. It
does not show that an action causes anything: the best customers may buy without the mailing. That needs a control group
which is scored but not treated. Say this when the user wants to prove the effect of a campaign. More on calibration,
cutoffs and costs: [references/evaluation.md](references/evaluation.md).

## Scripts

They are in the folder `scripts` of this skill (`${CLAUDE_SKILL_DIR}/scripts`). Run them, there is no need to read them.

```
python "${CLAUDE_SKILL_DIR}/scripts/audit_data.py" table.csv --target churned --features all --time date --horizon 90 --group customer
python "${CLAUDE_SKILL_DIR}/scripts/validate_logit.py" table.csv --target churned --features tenure,usage,plan \
    --time date --block Q --horizon 90 --group customer --top-share 0.1 --baseline=-usage --permute 20 --out results
```

Add `--score new.csv` to get a ranked list of new cases from the final model.

| Script | Purpose |
|:---|:---|
| `audit_data.py` | Events per parameter, leakage, constant and duplicate data, overlapping outcomes, collinearity, drift |
| `validate_logit.py` | Walk-forward or cross-validation with everything fitted inside, AUC with interval, shuffled control, uplift chart, comparison with a simple rule, calibration, cutoff, final coefficients, scores for new cases |

If a package is missing, tell the user which one and point to the README of the plugin. Do not install anything without asking.

They read CSV and Parquet. If the project has its own pipeline (Spark, Databricks, an existing scikit-learn code base),
work there, and use the scripts on an export as an independent check. Exit code 1 means a failed check or gate.

## Reporting

Lead with the answer: does it work, for what, and how sure is that. Then the figures on new data with intervals, the
uplift chart, and what the model cannot do. Name weaknesses of the data that inflate the result, such as missing failed
cases (survivorship), reused test periods and costs left out. If the model does not pass, say so plainly: "these data do
not predict it" is a result that saves money.
