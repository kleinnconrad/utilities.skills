"""Validate a logistic regression on data it has not seen, draw the uplift chart, and fit the final model.

Everything that learns from data (imputation, clipping, scaling, categories, coefficients, cutoff) is fitted on the
training rows of each split only.

With --time: walk-forward. Each test block is scored by a model trained on rows whose outcome was known before the
block starts. Without --time: cross-validation, split by --group if there is one.

Needs Python 3.12 or newer with pandas, numpy, scikit-learn, matplotlib, pyarrow (for Parquet files).

Usage:
    python validate_logit.py table.csv --target churned --features tenure,usage,plan --time date --horizon 90 --out results
    python validate_logit.py panel.parquet --target up --features ret_21,vol_21 --time date --horizon 180 \\
        --group ticker --per-date --ranks --C 0.1 --permute 20 --out results

    --per-date   the model ranks the rows of one date against each other: AUC per date, then the mean
    --ranks      numeric features as percentile ranks within their date (missing = middle)
    --permute    control: fit N times on shuffled outcomes; the real AUC must lie above all of them
    --gate-on    what decides: auc (default) or uplift (event rate of the top share). Choose before you look
    --baseline   a column as a simple rule to beat, highest values first; with a minus sign lowest first (--baseline=-tenure)
    --costs, --ks  yes/no cutoff from the cost of both errors, or at the largest KS distance in the training rows
    --score      score the rows of another file with the final model, highest first (scores.csv)

With --out: uplift_chart.png, uplift_table.csv, predictions.csv, summary.json. Exit code 1 if the gate is not passed.
"""
import argparse
import json
import math
import sys
from inspect import signature
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

PENALTY = "alpha" if "alpha" in signature(LogisticRegression).parameters else "C"       # alpha = 1 / C from scikit-learn 1.10
GROUPS = 10                # score groups of the uplift chart
LOW_AUC = 0.65             # below this the AUC alone says little about the use of the model


# ---------------------------------------------------------------- model
class Clip(TransformerMixin, BaseEstimator):
    """Limit extreme values to the 1st and 99th percentile of the training rows."""

    def fit(self, X, y=None):
        self.lo_, self.hi_ = np.nanpercentile(np.asarray(X, float), [1, 99], axis=0)
        return self

    def transform(self, X):
        return np.clip(np.asarray(X, float), self.lo_, self.hi_)

    def get_feature_names_out(self, names=None):
        return np.asarray(names, dtype=object)


def make_model(numeric, categorical, C, ranks):
    parts = []
    if numeric:
        steps = [SimpleImputer(strategy="constant", fill_value=0.0)] if ranks else [
            Clip(), SimpleImputer(strategy="median", add_indicator=True), StandardScaler()]
        parts.append(("num", make_pipeline(*steps), numeric))
    if categorical:
        parts.append(("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20, drop="first"), categorical))
    return make_pipeline(ColumnTransformer(parts, verbose_feature_names_out=False),
                         LogisticRegression(**{PENALTY: 1 / C if PENALTY == "alpha" else C}, max_iter=5000, tol=1e-6))


# ---------------------------------------------------------------- measures
def auc(p, y, w=None):
    """Area under the ROC curve with ties and row weights."""
    w = np.ones(len(y)) if w is None else w
    order = np.argsort(p, kind="mergesort")
    p, pos, neg = p[order], (w * y)[order], (w * (1 - y))[order]
    start = np.r_[0, np.flatnonzero(np.diff(p)) + 1]
    pos, neg = np.add.reduceat(pos, start), np.add.reduceat(neg, start)
    total = pos.sum() * neg.sum()
    return float((pos * (np.cumsum(neg) - neg / 2)).sum() / total) if total > 0 else math.nan


def interval(values):
    v = np.asarray(values, float)
    v = v[np.isfinite(v)]
    return (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) if len(v) > 20 else (math.nan, math.nan)


def boot_dates(series, block, reps, rng):
    """Moving-block bootstrap of the mean of a series of dates."""
    x = np.asarray(series, float)
    n = len(x)
    if n < 2 * block:
        return math.nan, math.nan
    pick = rng.integers(0, n - block + 1, size=(reps, math.ceil(n / block)))
    idx = (pick[:, :, None] + np.arange(block)).reshape(reps, -1)[:, :n]
    return interval(x[idx].mean(axis=1))


def weights(k, reps, rng):
    """How often each of k clusters is drawn, per replication."""
    for _ in range(reps):
        yield np.bincount(rng.integers(0, k, k), minlength=k).astype(float)


def calibration(p, y):
    """Intercept and slope of the outcome on the logit of the prediction: 0 and 1 are perfect."""
    q = np.clip(p, 1e-6, 1 - 1e-6)
    m = LogisticRegression(**{PENALTY: 1e-9 if PENALTY == "alpha" else 1e9}, max_iter=5000).fit(np.log(q / (1 - q))[:, None], y)
    return float(m.intercept_[0]), float(m.coef_[0][0])


def ks_cutoff(p, y):
    """Cutoff with the largest distance between the hit rates of both classes."""
    order = np.argsort(-p)
    tpr, fpr = np.cumsum(y[order]) / y.sum(), np.cumsum(1 - y[order]) / (1 - y).sum()
    return float(p[order][np.argmax(tpr - fpr)])


# ---------------------------------------------------------------- uplift chart
def uplift(t, share, reps, rng):
    """Event rate per score group and of the top share, against all rows. Groups are formed within a date or a test
    block (column where), because the event rate differs between them. Intervals draw whole clusters and are relative
    to all rows of the same draw: they show how sure the distance to the average is, not how the average moves."""
    t = t.copy()
    size = t.groupby("where")["p"].transform("size")
    rank = t.groupby("where")["p"].rank(ascending=False, method="first")
    t["group"] = np.ceil(rank * GROUPS / size).astype(int)
    t["top"] = rank <= np.maximum(1, np.floor(share * size + 0.5))
    code, names = pd.factorize(t["cluster"])
    k, y = len(names), t["y"].to_numpy(float)
    has_rule = "rule" in t
    if has_rule:                                 # the same number of rows per date or block, chosen by the simple rule
        by_rule = t.groupby("where")["rule"].rank(ascending=False, method="first")
        t["rule_top"] = by_rule <= np.maximum(1, np.floor(share * size + 0.5))

    def sums(mask):
        return np.bincount(code[mask], y[mask], k), np.bincount(code[mask], minlength=k).astype(float)
    everything = np.ones(len(t), bool)
    masks = [everything, t["top"].to_numpy()] + [(t["group"] == g).to_numpy() for g in range(1, GROUPS + 1)]
    masks += [t["rule_top"].to_numpy()] if has_rule else []
    hits, rows = (np.array(v) for v in zip(*(sums(m) for m in masks)))
    with np.errstate(divide="ignore", invalid="ignore"):
        rate = hits.sum(1) / rows.sum(1)
        draws = np.array([(hits @ w) / (rows @ w) for w in weights(k, reps, rng)])
        ratio = draws / draws[:, :1]
        lift, ends = interval(ratio[:, 1]), np.array([interval(c) for c in ratio[:, 2:2 + GROUPS].T]) * rate[0]
    table = pd.DataFrame({"group": range(1, GROUPS + 1), "rows": rows[2:2 + GROUPS].sum(1).astype(int), "event_rate": rate[2:2 + GROUPS],
                          "lower": ends[:, 0], "upper": ends[:, 1],
                          "lift": rate[2:2 + GROUPS] / rate[0]})
    blocks = t.groupby("block", sort=False).apply(
        lambda g: pd.Series({"top": g.loc[g["top"], "y"].mean(), "all": g["y"].mean(), "chosen": g["top"].sum(),
                             "caught": g.loc[g["top"], "y"].sum(), "events": g["y"].sum()}), include_groups=False)
    blocks = blocks.sort_index()
    best = (blocks["top"] / blocks["all"]).idxmax()
    rest = t[t["block"] != best]
    rule = {"rate": float(rate[-1]), "difference": interval(draws[:, 1] - draws[:, -1])} if has_rule else None
    return {"rule": rule, "table": table, "blocks": blocks, "base": float(rate[0]), "top": float(rate[1]), "lift": float(rate[1] / rate[0]),
            "lift_interval": lift, "blocks_ahead": int((blocks["top"] > blocks["all"]).sum()), "best_block": str(best),
            "lift_without_best": float(rest.loc[rest["top"], "y"].mean() / rest["y"].mean()) if len(blocks) > 1 else math.nan}


def draw(u, share, title, path):
    """Left: event rate per score group. Right: top share against all rows in each test block."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    ink, grey, grid, dark, light = "#191919", "#666666", "#e7e7e7", "#257de0", "#9dc8f7"
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": ink, "axes.labelcolor": grey,
                         "xtick.color": grey, "ytick.color": grey})
    tab, blocks = u["table"], u["blocks"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 5), dpi=130, gridspec_kw={"width_ratios": [3, 2]})
    acted = tab["group"] <= max(1, round(share * GROUPS))
    a.bar(tab["group"], tab["event_rate"], width=0.62, color=np.where(acted, dark, light), zorder=2)
    err = np.array([tab["event_rate"] - tab["lower"], tab["upper"] - tab["event_rate"]]).clip(min=0)
    a.errorbar(tab["group"], tab["event_rate"], yerr=np.nan_to_num(err), fmt="none", ecolor=grey, elinewidth=1.2, capsize=3, zorder=3)
    top = float(np.nanmax(np.r_[tab["upper"], tab["event_rate"]]))
    for g, r, hi in zip(tab["group"], tab["event_rate"], tab["upper"].fillna(tab["event_rate"])):
        a.text(g, max(hi, r) + top * 0.02, f"{r:.1%}", ha="center", va="bottom", fontsize=9, color=ink, zorder=5,
               bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
    a.axhline(u["base"], color=grey, lw=1.5, ls=(0, (6, 4)), zorder=4)
    a.text(GROUPS + 0.55, u["base"], f"all rows\n{u['base']:.1%}", va="center", ha="left", fontsize=9, color=grey)
    a.set_xlim(0.4, GROUPS + 0.5)
    a.set_ylim(0, top * 1.15)
    a.set_xticks(range(1, GROUPS + 1))
    a.set_xlabel("score group (1 = highest scores)")
    a.set_title("Event rate by score group", loc="left", fontsize=11, color=ink)

    x = np.arange(len(blocks))
    b.vlines(x, blocks["all"], blocks["top"], color=grid, lw=3, zorder=1)
    b.scatter(x, blocks["all"], s=64, color="white", edgecolor=grey, linewidth=1.8, zorder=2, label="all rows")
    b.scatter(x, blocks["top"], s=64, color=dark, zorder=3, label=f"top {share:.0%}")
    b.set_xticks(x, [str(i) for i in blocks.index], rotation=45 if len(x) > 6 else 0, ha="right" if len(x) > 6 else "center")
    b.set_xlim(-0.6, len(x) - 0.4)
    b.set_ylim(0, float(np.nanmax(blocks[["top", "all"]].to_numpy())) * 1.12)
    b.legend(frameon=False, loc="upper right", bbox_to_anchor=(1, 1.12), ncols=2, fontsize=9, labelcolor=ink, borderaxespad=0)
    b.set_title("Event rate per test block", loc="left", fontsize=11, color=ink)
    for ax in (a, b):
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis="y", color=grid, lw=1, zorder=0)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#c2c2c2")
        ax.tick_params(length=0)
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, fontweight="bold", color=ink)
    fig.text(0.01, 0.015, f"Out of sample. Dark bars: the top {share:.0%}. Lines on the bars: 95 % interval of the distance to all rows.", fontsize=9, color=grey)
    fig.tight_layout(rect=(0, 0.04, 1, 0.97), w_pad=4)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- splits
def splits(df, y, args):
    """List of (name, training rows, test rows)."""
    if not args.time:
        kind = StratifiedGroupKFold if args.group else StratifiedKFold
        folds = kind(args.folds, shuffle=True, random_state=args.seed).split(df, y, df[args.group] if args.group else None)
        return [(f"fold {i + 1}", a, b) for i, (a, b) in enumerate(folds)]
    period = df["_t"].dt.to_period(args.block)
    out = []
    for p in sorted(period.unique())[-args.test_blocks:]:
        test = np.flatnonzero((period == p).to_numpy())
        start = df["_t"].iloc[test].min()
        train = (df["_end"] < start) & (df["_t"] < start)
        if args.max_train_days:
            train &= df["_t"] >= start - pd.Timedelta(days=args.max_train_days)
        out.append((str(p), np.flatnonzero(train.to_numpy()), test))
    return out


def arguments():
    ap = argparse.ArgumentParser(description="Out-of-sample validation and uplift chart of a logistic regression.")
    ap.add_argument("data")
    ap.add_argument("--target", required=True)
    ap.add_argument("--features", required=True, help="comma separated; columns with text become categories")
    ap.add_argument("--categorical", default="", help="numeric columns that are categories")
    ap.add_argument("--time", help="date on which the features were known")
    ap.add_argument("--horizon", type=float, default=0, help="days until the outcome is known")
    ap.add_argument("--label-end", help="column with the date on which the outcome is known")
    ap.add_argument("--group", help="entity with several rows")
    ap.add_argument("--per-date", action="store_true")
    ap.add_argument("--ranks", action="store_true")
    ap.add_argument("--block", choices=["Y", "Q", "M"], default="Y", help="length of a test block (default: year)")
    ap.add_argument("--test-blocks", type=int, default=5)
    ap.add_argument("--max-train-days", type=float, help="longest training window")
    ap.add_argument("--folds", type=int, default=5, help="folds without --time")
    ap.add_argument("--C", type=float, default=1.0, help="inverse strength of the L2 regularization")
    ap.add_argument("--top-share", type=float, default=0.1, help="share of the rows you can act on (default 0.1)")
    ap.add_argument("--costs", help="cost of a false positive,cost of a false negative: sets the cutoff")
    ap.add_argument("--ks", action="store_true", help="cutoff at the largest KS distance")
    ap.add_argument("--baseline", help="column of a simple rule, for example support_calls or -tenure")
    ap.add_argument("--score", help="file with new rows to score")
    ap.add_argument("--min-rows", type=int, default=30, help="smallest date for an AUC with --per-date")
    ap.add_argument("--gate", type=float, default=0.5, help="the lower end of the AUC interval must lie above this")
    ap.add_argument("--gate-on", choices=["auc", "uplift"], default="auc")
    ap.add_argument("--permute", type=int, default=0)
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", help="folder for the chart, the tables and the summary")
    args = ap.parse_args()
    if (args.per_date or args.ranks) and not args.time:
        ap.error("--per-date and --ranks need --time")
    if args.score and not args.out:
        ap.error("--score needs --out")
    return args


def load(path):
    return pd.read_parquet(path) if path.endswith((".parquet", ".pq")) else pd.read_csv(path, sep=None, engine="python")


def inputs(df, numeric, categorical, args):
    """The columns of the model, before the steps that learn from data."""
    X = df[numeric + categorical].copy()
    for c in categorical:
        X[c] = X[c].astype("string").fillna("missing").astype(object)
    if args.ranks:
        X[numeric] = X[numeric].groupby(pd.to_datetime(df[args.time]).to_numpy()).rank(pct=True) - 0.5
    return X


def main():
    args = arguments()
    df = load(args.data)
    rule = args.baseline.lstrip("-") if args.baseline else None
    features = args.features.split(",")
    absent = [c for c in [args.target, *features, args.time, args.label_end, args.group, rule] if c and c not in df.columns]
    if absent:
        sys.exit(f"columns not found: {', '.join(absent)}")
    df = df[df[args.target].notna()].reset_index(drop=True)
    y = df[args.target].astype(int).to_numpy()
    if set(np.unique(y)) != {0, 1}:
        sys.exit("the target must contain 0 and 1")
    categorical = [c for c in features if c in args.categorical.split(",") or not pd.api.types.is_numeric_dtype(df[c])]
    numeric = [c for c in features if c not in categorical]
    X = inputs(df, numeric, categorical, args)
    if args.time:
        df["_t"] = pd.to_datetime(df[args.time])
        df["_end"] = pd.to_datetime(df[args.label_end]) if args.label_end else df["_t"] + pd.Timedelta(days=args.horizon)
    model = make_model(numeric, categorical, args.C, args.ranks)
    rng = np.random.default_rng(args.seed)

    # ---- out-of-sample predictions
    used, train_auc = [], []
    p, cut, block = np.full(len(y), np.nan), np.full(len(y), np.nan), np.full(len(y), None, dtype=object)
    fixed = None
    if args.costs:
        cost_fp, cost_fn = map(float, args.costs.split(","))
        fixed = cost_fp / (cost_fp + cost_fn)
    print(f"{len(y)} rows, event rate {y.mean():.1%}, {len(features)} features, C = {args.C:g}")
    print("test block   train rows  events   test rows  event rate   AUC train   AUC test")
    for name, tr, te in splits(df, y, args):
        if len(tr) == 0 or len(np.unique(y[tr])) < 2:
            print(f"{name:11} skipped: {len(tr)} training rows with a known outcome before this block")
            continue
        model.fit(X.iloc[tr], y[tr])
        p[te], fitted = model.predict_proba(X.iloc[te])[:, 1], model.predict_proba(X.iloc[tr])[:, 1]
        cut[te], block[te] = (fixed if fixed is not None else ks_cutoff(fitted, y[tr]) if args.ks else np.nan), name
        train_auc.append(auc(fitted, y[tr]))
        used.append((name, tr, te))
        print(f"{name:11} {len(tr):10d}  {int(y[tr].sum()):6d}  {len(te):10d}  {y[te].mean():10.1%}   {train_auc[-1]:9.3f}   "
              f"{auc(p[te], y[te]):8.3f}")
    if not used:
        sys.exit("no test block could be scored: shorter --horizon, --block Q or fewer --test-blocks")
    ok = np.flatnonzero(np.isfinite(p))
    po, yo = p[ok], y[ok]

    # ---- which rows belong together: they are drawn together in the bootstrap
    overlap, dates = 1, None
    if args.time:
        days = np.sort(df.loc[ok, "_t"].unique())
        step = np.median(np.diff(days)) / np.timedelta64(1, "D") if len(days) > 1 else 1
        overlap = max(1, math.ceil((df["_end"] - df["_t"]).dt.days.median() / max(step, 1)))
        dates = np.searchsorted(days, df.loc[ok, "_t"].to_numpy())
    if args.per_date:
        cluster, unit = dates // overlap, f"blocks of {overlap} dates"
    elif args.group:
        cluster, unit = pd.factorize(df.loc[ok, args.group])[0], args.group
    elif overlap > 1:
        cluster, unit = dates // overlap, f"blocks of {overlap} dates"
    else:
        cluster, unit = np.arange(len(ok)), "rows"

    # ---- AUC
    by_date = [(d, i) for d, i in pd.Series(dates).groupby(dates).indices.items() if len(i) >= args.min_rows] if args.per_date else []

    def overall(pred):
        if not args.per_date:
            return auc(pred, yo), None
        s = np.array([auc(pred[i], yo[i]) for _, i in by_date])
        s = s[np.isfinite(s)]
        return (float(s.mean()) if len(s) else math.nan), s

    value, series = overall(po)
    if args.per_date:
        lo, hi = boot_dates(series, overlap, args.boot, rng)
        how = f"mean of {len(series)} dates"
    else:
        k = cluster.max() + 1
        lo, hi = interval([auc(po, yo, w[cluster]) for w in weights(k, args.boot, rng)])
        how = "all test rows"
    inside = float(np.mean(train_auc))
    print(f"\nAUC out of sample {value:.3f}, 95 % interval {lo:.3f} to {hi:.3f} ({how}, drawn by {unit}); in sample {inside:.3f}")
    if inside - value > 0.1:
        print("overfitted: far better on the training rows. Fewer features or a smaller --C")

    shuffled = []
    for _ in range(args.permute):
        q = np.full(len(y), np.nan)
        for _, tr, te in used:
            ys = y[tr].copy()
            if args.per_date:
                for i in df.iloc[tr].reset_index(drop=True).groupby("_t").indices.values():
                    ys[i] = rng.permutation(ys[i])
            else:
                ys = rng.permutation(ys)
            q[te] = model.fit(X.iloc[tr], ys).predict_proba(X.iloc[te])[:, 1]
        shuffled.append(overall(q[ok])[0])
    if shuffled:
        print(f"control with shuffled outcomes: AUC {min(shuffled):.3f} to {max(shuffled):.3f} in {args.permute} runs, "
              f"{sum(s >= value for s in shuffled)} of them as good as the model")

    # ---- uplift chart
    scored = pd.DataFrame({"p": po, "y": yo, "where": dates if args.per_date else block[ok], "block": block[ok],
                           "cluster": cluster})
    if rule:
        v = df.loc[ok, rule].astype(float).to_numpy() * (-1 if args.baseline.startswith("-") else 1)
        # equal values in random order, missing values last
        scored["rule"] = pd.Series(v).fillna(-np.inf).rank(method="min").to_numpy() + rng.random(len(v))
    u = uplift(scored, args.top_share, args.boot, rng)
    print("\nscore group     rows   event rate        95 % interval   lift")
    for r in u["table"].itertuples():
        print(f"{r.group:11d}  {r.rows:7d}   {r.event_rate:10.1%}   {r.lower:8.1%} to {r.upper:6.1%}   {r.lift:4.2f}")
    l0, l1 = u["lift_interval"]
    print(f"top {args.top_share:.0%}: event rate {u['top']:.1%} against {u['base']:.1%} of all rows, lift {u['lift']:.2f} "
          f"({l0:.2f} to {l1:.2f}); ahead in {u['blocks_ahead']} of {len(u['blocks'])} test blocks; "
          f"without the best block ({u['best_block']}) {u['lift_without_best']:.2f}")
    print("test block     chosen   events caught   of all events")
    for name, r in u["blocks"].iterrows():
        print(f"{name:11}  {int(r['chosen']):7d}   {int(r['caught']):13d}   {r['caught'] / max(r['events'], 1):13.1%}")
    chosen, caught, events = (int(u["blocks"][c].sum()) for c in ("chosen", "caught", "events"))
    print(f"{'total':11}  {chosen:7d}   {caught:13d}   {caught / max(events, 1):13.1%}")
    if rule:
        d0, d1 = u["rule"]["difference"]
        print(f"simple rule ({'lowest' if args.baseline.startswith('-') else 'highest'} {rule}): event rate {u['rule']['rate']:.1%} in the same number of "
              f"rows; the model is {u['top'] - u['rule']['rate']:+.1%} ahead ({d0:+.1%} to {d1:+.1%})"
              + ("" if d0 > 0 else ". This can be chance: the simple rule may be enough"))

    # ---- probabilities and decision
    rows = np.concatenate([te for _, _, te in used])
    base = np.concatenate([np.full(len(te), y[tr].mean()) for _, tr, te in used])
    loss, loss0 = log_loss(y[rows], p[rows]), log_loss(y[rows], base)
    a, b = calibration(po, yo)
    print(f"\nlog loss {loss:.4f}, with the event rate of the training rows alone {loss0:.4f} ({abs(1 - loss / loss0):.1%} {'better' if loss < loss0 else 'WORSE: the probabilities are useless'})")
    print(f"mean prediction {po.mean():.1%}, event rate {yo.mean():.1%}; calibration slope {b:.2f} (1 is ideal, below 1 the "
          "predictions are too extreme)")
    if args.costs or args.ks:
        hit = po >= cut[ok]
        tp, fp, fn, tn = (int(v.sum()) for v in (hit & (yo == 1), hit & (yo == 0), ~hit & (yo == 1), ~hit & (yo == 0)))
        source = f"{fixed:.3f} from the costs" if fixed is not None else \
            f"{np.nanmin(cut):.3f} to {np.nanmax(cut):.3f} (largest KS distance in the training rows)"
        print(f"cutoff {source}: {tp} true and {fp} false positives, {tn} true and {fn} false negatives; "
              f"precision {tp / max(tp + fp, 1):.1%}, recall {tp / max(tp + fn, 1):.1%}")

    # ---- final model
    model.fit(X, y)
    coef = pd.Series(model[-1].coef_[0], index=model[0].get_feature_names_out()).sort_values(key=abs, ascending=False)
    print(f"\nfinal model on all {len(y)} rows with an outcome, odds ratio per {'full range of ranks' if args.ranks else 'standard deviation'}"
          " (categories: against the reference)")
    for k, v in coef.head(25).items():
        print(f"  {k:32} {v:+.3f}   {math.exp(v):6.2f}")

    # ---- verdict
    good_auc = bool(lo > args.gate)
    good_uplift = bool(l0 > 1 and u["blocks_ahead"] >= 2 / 3 * len(u["blocks"]))
    passed = good_auc if args.gate_on == "auc" else good_uplift
    print(f"\n{'PASSED' if passed else 'NOT PASSED'} (gate on {args.gate_on}). AUC: lower end {lo:.3f}, required above {args.gate:g}, "
          f"{'yes' if good_auc else 'no'}. Uplift: lift of the top {args.top_share:.0%} above 1 and stable, {'yes' if good_uplift else 'no'}")
    if good_auc and good_uplift and value < LOW_AUC:
        print(f"the AUC of {value:.2f} alone says little. In the top {args.top_share:.0%} the event is {u['lift']:.2f} times as frequent as on "
              "average: judge the use by that and by the uplift chart")
    elif good_auc and not good_uplift:
        print("the model ranks, but not where you act: look at the uplift chart for the groups in which it separates")
    elif good_uplift and not good_auc:
        print("only the top group stands out. It may be real or chance: confirm it on new data before using it")

    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        draw(u, args.top_share, f"Uplift chart: {args.target}, AUC {value:.3f}", out / "uplift_chart.png")
        u["table"].to_csv(out / "uplift_table.csv", index=False)
        df.iloc[ok].drop(columns=["_t", "_end"], errors="ignore").assign(test_block=block[ok], prediction=po).to_csv(
            out / "predictions.csv", index=False)
        summary = {"settings": vars(args), "passed": passed, "gate_on": args.gate_on, "auc": value, "auc_interval": [lo, hi], "auc_train": inside,
                   "auc_shuffled": shuffled, "top_share": args.top_share, "lift": u["lift"], "lift_interval": [l0, l1],
                   "blocks_ahead": u["blocks_ahead"], "test_blocks": [n for n, _, _ in used],
                   "lift_without_best_block": u["lift_without_best"], "share_of_events_caught": caught / max(events, 1),
                   "simple_rule": u["rule"], "log_loss": loss, "log_loss_base": loss0,
                   "calibration_intercept": a, "calibration_slope": b, "intercept": float(model[-1].intercept_[0]), "coefficients": coef.to_dict()}
        (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"wrote uplift_chart.png, uplift_table.csv, predictions.csv and summary.json to {out}")
        if args.score:
            new = load(args.score)
            lost = [c for c in features + ([args.time] if args.ranks else []) if c not in new.columns]
            if lost:
                sys.exit(f"{args.score}: columns not found: {', '.join(lost)}")
            new = new.assign(score=model.predict_proba(inputs(new, numeric, categorical, args))[:, 1])
            new.sort_values("score", ascending=False).to_csv(out / "scores.csv", index=False)
            print(f"scored {len(new)} new rows: {out / 'scores.csv'}" + ("" if passed else ". The model did NOT pass, do not use the scores"))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
