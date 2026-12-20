# Model report: <outcome>

**Answer:** <works / works for the top x % only / does not work>, because <one sentence with the main figure and its interval>.

| | |
|:---|:---|
| Event and horizon | |
| Moment of prediction | |
| Use, share that can be acted on | |
| Data: rows, entities, events, period | |
| Variables, and why these | |
| Decided before looking | outcome, variables, test period, deciding measure |

## Result on new data

| Measure | Value | 95 % interval |
|:---|---:|---:|
| AUC out of sample (in training: ...) | | |
| Event rate in the top ... % (all: ...) | | |
| Lift of the top ... % | | |
| Share of all events that are in the top ... % | | |
| Simple rule: event rate in the same number of cases | | |
| Test periods in which the top is above the average | ... of ... | |
| AUC with shuffled outcomes | | |
| Calibration slope | | |

![Uplift chart](uplift_chart.png)

What the chart shows: <one or two sentences>.

## Decision rule

Cutoff or number of cases, how it was chosen, precision and recall, expected benefit in money.

## What drives the score

The strongest variables with direction. Associations, not causes.

## Limits

What may make the result look too good, what the model cannot do, when it has to be refitted.

## Monitoring

Which predictions are stored, when their outcomes are known, at which value the model is stopped.
