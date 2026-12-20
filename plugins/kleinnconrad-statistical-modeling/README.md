# Statistical modeling

Two skills that help Claude to build predictive models which still hold on new data, and to draw samples of the right size. They come from real projects: a stock ranking whose first version looked perfect in training and had no skill in reality, a checklist for generalized linear models, and a sampling tool for Delta tables.

## Skills

| Skill | What it does |
|:---|:---|
| `building-logistic-regression-models` | Checks the data for leakage and too few events, tests a logistic regression on later periods, reports the AUC with its interval, draws an uplift chart by score group, compares the model with a simple rule, and writes a report |
| `drawing-samples-for-modeling` | Chooses the right formula (Cochran for a share, events and parameters for a model, power for a comparison), then draws random, stratified, entity or rare-event samples for pandas, Spark and SQL |

## Examples

* "Predict churn from this table. Is the model any good, and what should I tell marketing?"
* "My model has an AUC of 0.95 in training and fails in production. Why?"
* "How many rows do I need for a model with 20 variables, and how do I draw them from a Delta table?"

## Requirements

The instructions work without any installation. The scripts need Python 3.12 or newer with five packages, which you install once:

```
pip install pandas numpy scikit-learn matplotlib pyarrow
```

## What the plugin runs, reads and sends

* Claude runs the Python scripts in `skills/*/scripts` on files that you name. You can read all of them, they are short and not compiled.
* The scripts read your CSV or Parquet file and write results only to the folder that you give with `--out`.
* Nothing is sent anywhere: no network access, no telemetry, no account, no keys. There are no hooks, no background processes and no MCP servers, and the plugin installs nothing by itself.
* `evals` holds test prompts and an invented customer table. They are not used when the skills run.

## Limits

The results are statistics, not advice. A model that passes the tests can still fail when the world changes. Check data protection rules before you use personal data.

## License

[MIT](LICENSE). Source and questions: [kleinnconrad/utilities.skills](https://github.com/kleinnconrad/utilities.skills).
