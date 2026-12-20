# Evaluation

## Which measure for which use

| Use of the model | Look first at | Then at |
|:---|:---|:---|
| Act on the top x % | Uplift chart, event rate and lift of the top share, per test period | AUC |
| Use the probability itself (price, expected value, provision) | Calibration, log loss against the plain event rate | AUC |
| Decide yes or no for each case | Confusion matrix at a cutoff from the costs | Calibration |
| Compare two models | Difference on the same test rows with interval | Uplift chart of both |

Do not use accuracy. With 5 % events, "never" is right in 95 % of the cases.

## Uplift chart

Produced by `validate_logit.py --out`. How to read it: section on diagnostics in SKILL.md. Practical points:

- **Set `--top-share` to the share you can really act on.** If the call centre can reach 500 of 20,000 customers, it is 0.025.
- **Form the groups within a period** (the script does), otherwise a period with many events fills the top groups.
- **Mean values need a second look.** If the result is an amount or a return, check the median and the figure without the best
  period too. A few large cases can carry the mean.
- **Translate it into money:** cases in the top group x (event rate of the top group - average) x value of an event - cost of
  the action. This is often the sentence that decides.

## Lift or causal uplift

| Question | Needed |
|:---|:---|
| "Who will buy?" | Scores and outcomes: the uplift chart of this skill |
| "Whom does the mailing make buy?" | An experiment: a random part of the selected cases gets no mailing |

Without the control group, the difference between the top group and the average shows how well the model selects, not what
the action achieves. A simple design: score all, take the top group, leave out a random part of it, and compare.

Calculate first whether the experiment can show anything: `sample_size.py compare` of the skill drawing-samples-for-modeling. If 20 % of the
top group leave and calls would save every fourth one, 906 cases per group are needed. With 100 calls per quarter that takes
years: enlarge the group, leave out half of it, and collect over several quarters, or say that the effect will stay unknown.

## Calibration

- Slope 1 and intercept 0 are ideal. A slope below 1 means that the predictions are too extreme (overfitting), above 1 too timid
  (strong regularization).
- A different event rate in the new period shifts all probabilities. The ranking stays usable. Correct the intercept with recent data.
- Class weights and sampled non-events destroy the calibration. Correct the intercept or do without.
- If the log loss is not better than that of the plain event rate, the probabilities are useless even if the ranking is not.

## Cutoff

1. **With costs, if the probabilities are calibrated:** cutoff = cost of a false positive / (cost of a false positive + cost of a
   false negative). A missed case that costs four times as much as a false alarm gives 1 / 5 = 0.20. Option `--costs 1,4`.
2. **With a capacity:** no cutoff, take the top n.
3. **Without both:** the point of the largest distance between the two classes (KS), option `--ks`. It treats both errors as equally bad, which is
   rarely true, so name this assumption.

Choose the cutoff on the training rows and report the confusion matrix on the test rows. A cutoff that was chosen on the test
rows makes the matrix look better than it is. Type I error: false positive, type II error: false negative.

## Plain words for the result

- AUC 0.56: "If you take one case with the event and one without, the model gives the right one the higher score in 56 of 100 tries."
- Lift 1.8 in the top 10 %: "Among the 10 % with the highest scores, the event is 1.8 times as frequent as on average."
- Not passed: "On data the model has not seen, it cannot tell the cases apart better than chance."
