# Sample size

## Contents
- [One share: Cochran](#one-share-cochran)
- [A logistic regression](#a-logistic-regression)
- [Two groups](#two-groups)
- [Rows that belong together](#rows-that-belong-together)

## One share: Cochran

n0 = z² p (1 - p) / e², then for a table with N rows: n = n0 / (1 + (n0 - 1) / N), rounded up.

- **z:** 1.645 for 90 %, 1.960 for 95 %, 2.576 for 99 % confidence.
- **p:** expected share. 0.5 gives the largest sample and is right if nothing is known.
- **e:** margin of error as an absolute value. 0.05 means 5 percentage points, not 5 % of p.

| Rows in the table | n (95 %, p = 0.5, e = 0.05) |
|---:|---:|
| 1,000 | 278 |
| 10,000 | 370 |
| unlimited | 385 |

Remarks:

- The size hardly depends on the size of the table. "10 % of the rows" is not a rule.
- Half the margin of error needs four times the rows.
- For a rare property choose e relative to p: a share of 2 % within 5 points is no information. Use 0.5 points (3,012 rows).
- It holds for one statement about the whole. Ten regions with 5 points each need about 385 rows per region.
- It assumes a simple random sample. People who do not answer, or rows that are missing for a reason, are not covered by any size.

## A logistic regression

Two ways to look at it, take the larger number:

1. **Events per parameter:** at least 10 events of the rarer class per coefficient. Plan with 10, aim for 20. A category with 5 values has 4
   coefficients. Variables that were tried and dropped count.
2. **Criteria of Riley et al. (2019):** enough rows that the coefficients are inflated by at most 10 %, that the fit in training is
   honest, and that the event rate itself is exact (to 5 points, for rare events to a third of the rate). This needs the expected strength, as an AUC or a Cox-Snell R². Take it from an
   earlier model. If there is none, calculate with 0.70 and show 0.65 and 0.75 next to it: the weaker the signal, the more rows.

Examples from `sample_size.py model`:

| Event rate | Parameters | Expected AUC | Training rows | Events |
|---:|---:|---:|---:|---:|
| 17.4 % | 24 | R² 0.288 (published example) | 662 | 115 |
| 5 % | 12 | 0.70 | 4,190 | 210 |

Add the test: at least 100 events, better 200, in rows that are not used for training.

If there are not enough events, the order of the remedies is: fewer parameters, stronger regularization, a longer period, a more
frequent event that points in the same direction (three missed payments instead of a default). Duplicating events creates no
information.

## Two groups

For "does B convert better than A" the size depends on the smallest difference that matters, not on the margin of error:

`sample_size.py compare --base 0.10 --other 0.12` gives 3,841 rows per group for 80 % power at 95 % confidence.

Fix the size before the test starts. Stopping as soon as the difference is significant finds differences that do not exist.

## Rows that belong together

If each entity contributes m rows and they resemble each other with the correlation r, the sample is worth less by the design
effect 1 + (m - 1) r. Example: 10 rows per customer, r = 0.3: 3.7. 3,700 rows then carry as much as 1,000 independent ones. Use
`--design-effect 3.7`. If r is unknown, count the entities and not the rows.

The same holds for time: monthly rows with a six-month outcome overlap, and six rows carry about one independent outcome.
