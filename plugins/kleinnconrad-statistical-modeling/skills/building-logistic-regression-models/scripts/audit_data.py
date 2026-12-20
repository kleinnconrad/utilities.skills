# /// script
# requires-python = ">=3.10"
# dependencies = ["pandas>=2.2", "numpy>=1.26", "pyarrow>=15"]
# ///
"""Check a modelling table before a logistic regression is fitted.

Finds the problems that make a model look good and fail later: too few events, features that know the answer, rows
that are not independent, features that cannot carry the signal, collinearity, a drifting event rate.

Usage:
    uv run audit_data.py table.csv --target churned --features age,tenure,plan
    uv run audit_data.py table.parquet --target y --features all --time date --horizon 180 --group customer_id

    --features all   every column except target, time, label end and group
    --horizon        days from the row date to the day on which the outcome is known
    --per-date       the model ranks the rows of one date against each other

Lines start with FAIL (do not fit yet), WARN (decide and note it) or ok. Exit code 1 if there is a FAIL.
"""
import argparse
import sys

import numpy as np
import pandas as pd

MIN_EVENTS_PER_PARAMETER = 10      # common rule of thumb (Peduzzi et al., 1996); more is better
LEAK_AUC = 0.90                    # a single feature this good usually contains the outcome
MAX_VIF = 10.0


def load(path):
    if str(path).endswith((".parquet", ".pq")):
        return pd.read_parquet(path)
    return pd.read_csv(path, sep=None, engine="python")


def auc(score, y):
    """Area under the ROC curve from average ranks."""
    r = pd.Series(score).rank().to_numpy()
    pos = int(y.sum())
    neg = len(y) - pos
    return (r[y == 1].sum() - pos * (pos + 1) / 2) / (pos * neg)


def main():
    ap = argparse.ArgumentParser(description="Audit a table before a logistic regression.")
    ap.add_argument("data")
    ap.add_argument("--target", required=True, help="column with 0 and 1")
    ap.add_argument("--features", required=True, help="comma separated, or all")
    ap.add_argument("--time", help="column with the date on which the features were known")
    ap.add_argument("--horizon", type=float, default=0, help="days until the outcome is known")
    ap.add_argument("--label-end", help="column with the date on which the outcome is known (instead of --horizon)")
    ap.add_argument("--group", help="column of the entity: customer, patient, stock")
    ap.add_argument("--per-date", action="store_true")
    args = ap.parse_args()

    df = load(args.data)
    special = [c for c in (args.target, args.time, args.label_end, args.group) if c]
    features = [c for c in df.columns if c not in special] if args.features == "all" else args.features.split(",")
    missing = [c for c in special + features if c not in df.columns]
    if missing:
        sys.exit(f"columns not found: {', '.join(missing)}. Available: {', '.join(map(str, df.columns))}")
    if args.per_date and not args.time:
        ap.error("--per-date needs --time")
    failed = 0

    def say(level, text):
        nonlocal failed
        failed += level == "FAIL"
        print(f"{level:4} {text}")

    # target
    unknown = int(df[args.target].isna().sum())
    if unknown:
        say("WARN", f"{unknown} rows without an outcome are left out. Are they unknown for a reason that the model should know?")
        df = df[df[args.target].notna()]
    values = set(pd.unique(df[args.target]))
    if not values <= {0, 1, True, False} or len(values) < 2:
        sys.exit(f"FAIL the target must contain 0 and 1, it contains {sorted(map(str, values))[:6]}")
    y = df[args.target].astype(int).to_numpy()
    n, events = len(y), int(min(y.sum(), len(y) - y.sum()))
    print(f"     {n} rows, event rate {y.mean():.1%}, {events} in the smaller class")

    # parameters and events
    numeric = [c for c in features if pd.api.types.is_numeric_dtype(df[c])]
    levels = {c: df[c].nunique() for c in features if c not in numeric}
    params = len(numeric) + sum(max(k - 1, 1) for k in levels.values())
    per = events / max(params, 1)
    say("ok" if per >= 2 * MIN_EVENTS_PER_PARAMETER else "WARN" if per >= MIN_EVENTS_PER_PARAMETER else "FAIL",
        f"{per:.1f} events per parameter ({params} parameters)"
        + ("" if per >= 2 * MIN_EVENTS_PER_PARAMETER else f". Below {MIN_EVENTS_PER_PARAMETER} the coefficients are mostly "
           "noise: fewer features, stronger regularization or more data"))
    for c, k in levels.items():
        if k > 20:
            say("WARN", f"{c}: {k} categories. An identifier, or group the rare ones")

    # independence
    dup = int(df.duplicated(subset=features + [args.target] + ([args.time] if args.time else [])).sum())
    if dup:
        say("WARN", f"{dup} duplicate rows: the same case in training and test makes the test too easy")
    if args.group:
        g = df.groupby(args.group).size()
        if g.max() > 1:
            say("WARN", f"{len(g)} different {args.group}, up to {g.max()} rows each: split by {args.group} or by time, "
                        "and count the groups, not the rows, for uncertainty")
    if args.time:
        t = pd.to_datetime(df[args.time], errors="coerce")
        if t.isna().any():
            sys.exit(f"FAIL {int(t.isna().sum())} dates in {args.time} cannot be read")
        length = (pd.to_datetime(df[args.label_end]) - t).dt.days if args.label_end else pd.Series(args.horizon, index=df.index)
        if (length < 0).any():
            say("FAIL", f"{int((length < 0).sum())} outcomes are known before the date of their row")
        h = float(length.median())
        days = np.sort(t.unique())
        step = float(np.median(np.diff(days)) / np.timedelta64(1, "D")) if len(days) > 1 else 0
        if h > 0 and step and step < h:
            span = (days[-1] - days[0]) / np.timedelta64(1, "D")
            say("WARN", f"outcomes overlap: a row every {step:.0f} days, each outcome takes {h:.0f} days. The period holds only "
                        f"about {max(1, round(span / h))} independent outcome windows per entity. Leave a gap between "
                        "training and test, and take confidence intervals over blocks of dates")
        if h == 0:
            say("WARN", "no --horizon: the outcome counts as known on the date of the row. Set it if the outcome needs time")
        rate = pd.Series(y, index=t.dt.year.to_numpy()).groupby(level=0).agg(["mean", "size"])
        if len(rate) > 1:
            print("     event rate by year: " + ", ".join(f"{k} {r['mean']:.1%} (n={int(r['size'])})" for k, r in rate.iterrows()))
            big = rate[rate["size"] >= 50]["mean"]
            if len(big) > 1 and big.max() > 1.5 * max(big.min(), 1e-9):
                say("WARN", "the event rate changes a lot between years: test on later data, and check the calibration there")
    else:
        say("WARN", "no --time: if the model will score future cases, the rows need a date for an honest test")

    # features
    for c in features:
        s, share = df[c], float(df[c].isna().mean())
        if s.nunique(dropna=True) < 2:
            say("FAIL", f"{c}: constant")
            continue
        if share > 0.3:
            say("WARN", f"{c}: {share:.0%} missing")
        if share > 0.01:
            gap = abs(y[s.isna().to_numpy()].mean() - y[s.notna().to_numpy()].mean())
            if gap > 0.1:
                say("WARN", f"{c}: the event rate differs by {gap:.0%} between missing and filled. Missing is information, or a "
                            "trace of the outcome: find out when the value is written")
        if args.per_date and c in numeric and (df.groupby(args.time)[c].nunique() <= 1).all():
            say("FAIL", f"{c}: the same value for all rows of a date. It cannot rank them, it only recognizes periods")
        if c in numeric:
            ok = s.notna().to_numpy()
            if 0 < y[ok].sum() < ok.sum():
                a = auc(s.to_numpy()[ok], y[ok])
                a = max(a, 1 - a)
                if a >= LEAK_AUC:
                    say("FAIL", f"{c}: AUC {a:.2f} on its own. Too good: is it known before the outcome?")
        else:
            rate = df.assign(_y=y).groupby(c)["_y"].agg(["mean", "size"])
            sure = rate[(rate["size"] >= 20) & ((rate["mean"] == 0) | (rate["mean"] == 1))]
            if args.group:
                kinds = df.groupby(args.group)[c].nunique()
                several = df.groupby(args.group).size() > 1
                if several.any() and (kinds[several] > 1).mean() > 0.5:
                    say("WARN", f"{c}: changes within most {args.group}. Is that plausible, or is the column wrong?")
            if len(sure):
                say("WARN", f"{c}: {len(sure)} categories with 20 or more rows have only one outcome, for example {sure.index[0]!r}")

    # collinearity: diagonal of the inverse correlation matrix, the same as a regression with intercept
    X = df[numeric].fillna(df[numeric].median()).astype(float)
    X = X.loc[:, X.std() > 0]
    if X.shape[1] > 1:
        vif = pd.Series(np.diag(np.linalg.pinv(np.corrcoef(X.to_numpy().T))), index=X.columns)
        corr = X.corr().abs()
        for c, v in vif[vif > MAX_VIF].sort_values(ascending=False).items():
            other = corr[c].drop(c).idxmax()
            say("WARN", f"{c}: VIF {v:.0f}, closest to {other}. The prediction does not suffer much, the single coefficients do")

    print(f"     {failed} problems that should be solved before fitting")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
