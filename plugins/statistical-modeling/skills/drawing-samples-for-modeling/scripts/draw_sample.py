# /// script
# requires-python = ">=3.10"
# dependencies = ["pandas>=2.2", "numpy>=1.26", "pyarrow>=15"]
# ///
"""Draw a reproducible random sample from a CSV or Parquet file and check it against the source.

Usage:
    uv run draw_sample.py table.csv --n 385 --out sample.csv                      simple random sample, exact size
    uv run draw_sample.py table.csv --n 2000 --strata region --out sample.csv     same shares of each region
    uv run draw_sample.py table.csv --n 500 --group customer_id --out sample.csv  500 customers with all their rows
    uv run draw_sample.py table.csv --keep-events churned --ratio 4 --out sample.csv
                                  all events and 4 non-events per event, with weights and the correction of the intercept
    ... --one-row-per customer_id --time month    first reduces the table to one random month per customer; combines with the
                                  methods above

The sample gets a column sample_weight: how many rows of the source one row stands for. Next to it, <out>.json records
the source, the seed and the method. For Spark and Delta tables use assets/spark_sampling.py.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def load(path):
    p = str(path)
    return pd.read_parquet(p) if p.endswith((".parquet", ".pq")) else pd.read_csv(p, sep=None, engine="python")


def allocate(sizes, n):
    """Rows per stratum in proportion to its size, at least 1 each, exactly n in total (largest remainders)."""
    exact = sizes / sizes.sum() * n
    take = np.maximum(np.floor(exact), 1).astype(int)
    while take.sum() > n:
        over = (take - exact).where(take > 1)
        take[over.idxmax()] -= 1
    for k in (exact - np.floor(exact)).sort_values(ascending=False).index:
        if take.sum() >= n:
            break
        if take[k] < sizes[k]:
            take[k] += 1
    return take


def compare(source, sample, weight, columns):
    """Columns in which the weighted sample differs more from the source than chance explains."""
    odd = []
    effective = weight.sum() ** 2 / (weight ** 2).sum()
    for c in columns:
        s, t = source[c], sample[c]
        if pd.api.types.is_numeric_dtype(s) and s.nunique() > 2:
            sd = s.std()
            ok = t.notna()
            if sd and ok.any():
                diff = (np.average(t[ok], weights=weight[ok]) - s.mean()) / (sd / math.sqrt(effective))
                if abs(diff) > 4:
                    odd.append(f"{c}: mean {np.average(t[ok], weights=weight[ok]):.4g} in the sample, {s.mean():.4g} in the source")
        elif s.nunique() <= 50:
            p = s.astype("string").fillna("missing").value_counts(normalize=True)
            q = weight.groupby(t.astype("string").fillna("missing")).sum() / weight.sum()
            for k, v in p.items():
                if abs(q.get(k, 0) - v) > 4 * math.sqrt(v * (1 - v) / effective) + 1e-12:
                    odd.append(f"{c} = {k}: {q.get(k, 0):.1%} in the sample, {v:.1%} in the source")
    return odd


def main():
    ap = argparse.ArgumentParser(description="Reproducible random sample with weights and a check.")
    ap.add_argument("data")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, help="rows, or entities with --group")
    ap.add_argument("--strata", help="columns, comma separated")
    ap.add_argument("--group", help="column of the entity: whole entities are drawn")
    ap.add_argument("--keep-events", metavar="TARGET", help="column with 0 and 1: keep every 1")
    ap.add_argument("--ratio", type=float, default=4, help="non-events per event with --keep-events (default 4)")
    ap.add_argument("--one-row-per", metavar="ENTITY", help="at most one row per entity, needs --time")
    ap.add_argument("--time", help="column with the period (month, quarter)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    if sum(map(bool, (args.strata, args.group, args.keep_events))) > 1:
        ap.error("choose one of --strata, --group and --keep-events")
    if args.one_row_per and (not args.time or args.group):
        ap.error("--one-row-per needs --time and does not go together with --group")
    if not args.keep_events and not args.n:
        ap.error("--n is missing (see sample_size.py)")
    if args.n is not None and args.n < 1 or args.ratio <= 0:
        ap.error("--n and --ratio must be greater than 0")
    if Path(args.out).resolve() == Path(args.data).resolve():
        ap.error("--out would overwrite the source")

    df = load(args.data)
    needed = (args.strata or "").split(",") + [args.group, args.keep_events, args.one_row_per, args.time]
    absent = [c for c in needed if c and c not in df.columns]
    if absent:
        sys.exit(f"columns not found: {', '.join(absent)}")
    if df.empty:
        sys.exit("the source is empty")
    rng = np.random.default_rng(args.seed)
    weight = pd.Series(1.0, index=df.index)
    info = {"source": str(args.data), "rows_in_source": len(df), "seed": args.seed,
            "source_sha256": hashlib.sha256(Path(args.data).read_bytes()).hexdigest()}
    if args.one_row_per:
        # a random period per entity, not a random row: otherwise entities with few rows would be preferred
        periods = np.sort(df[args.time].dropna().unique())
        code, names = pd.factorize(df[args.one_row_per])
        pick = periods[rng.integers(0, len(periods), len(names))]
        df = df[(code >= 0) & (df[args.time].to_numpy() == np.where(code >= 0, pick[code], periods[0]))]
        if df[args.one_row_per].duplicated().any():
            sys.exit(f"{args.one_row_per} has several rows in the same {args.time}")
        weight = weight.loc[df.index]
        info.update(one_row_per=args.one_row_per, periods=len(periods), rows_after_reduction=len(df))
        print(f"one random {args.time} of {len(periods)} per {args.one_row_per}: {len(df)} of {info['rows_in_source']} rows left")

    if args.keep_events:
        y = df[args.keep_events]
        if not set(y.dropna().unique()) <= {0, 1} or y.isna().any() or y.nunique() < 2:
            sys.exit(f"{args.keep_events} must contain 0 and 1 and no missing values")
        ones, zeros = df.index[y == 1], df.index[y == 0]
        k = min(len(zeros), round(len(ones) * args.ratio))
        pick = np.sort(np.r_[ones, rng.choice(zeros, k, replace=False)])
        weight[zeros] = len(zeros) / k
        offset = math.log(k / len(zeros))
        info.update(method="all events, random non-events", events=len(ones), non_events=k, non_event_fraction=k / len(zeros),
                    intercept_correction=offset)
    elif args.group:
        names = df[args.group].dropna().unique()
        k = min(args.n, len(names))
        pick = df.index[df[args.group].isin(rng.choice(names, k, replace=False))]
        weight[:] = len(names) / k
        info.update(method=f"random {args.group}", entities=k, entities_in_source=len(names))
    elif args.strata:
        keys = args.strata.split(",")
        strata = df[keys].astype("string").fillna("missing").agg(" | ".join, axis=1)
        sizes = strata.value_counts().sort_index()
        n = min(args.n, len(df))
        if n < len(sizes):
            sys.exit(f"{len(sizes)} strata need at least {len(sizes)} rows")
        take = allocate(sizes, n)
        pick = np.sort(np.concatenate([rng.choice(df.index[strata == k], take[k], replace=False) for k in sizes.index]))
        weight = strata.map(sizes / take).astype(float)
        info.update(method=f"stratified by {args.strata}", rows_per_stratum={k: int(v) for k, v in take.items()})
    else:
        k = min(args.n, len(df))
        pick = np.sort(rng.choice(df.index, k, replace=False))
        weight[:] = len(df) / k
        info.update(method="simple random sample without replacement")

    sample, w = df.loc[pick], weight.loc[pick]
    out = sample.assign(sample_weight=w)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(args.out, index=False) if args.out.endswith((".parquet", ".pq")) else out.to_csv(args.out, index=False)
    info["rows"] = len(out)
    Path(args.out + ".json").write_text(json.dumps(info, indent=2), encoding="utf-8")

    print(f"{len(out)} of {len(df)} rows, {info['method']}, seed {args.seed}: {args.out}")
    if args.keep_events:
        print(f"{info['events']} events and {info['non_events']} of {len(zeros)} non-events. A model on this sample predicts too high "
              f"probabilities: add {offset:.4f} to its intercept, or fit with sample_weight")
    small = [k for k, v in info.get("rows_per_stratum", {}).items() if v < 30]
    if small:
        print(f"{len(small)} strata have fewer than 30 rows, too few for a statement of their own: {', '.join(small[:5])}")
    if args.group:
        print("rows of one entity belong together: split and calculate intervals by entity")
        return                       # the row check below assumes independent rows
    odd = compare(df, sample, w, df.columns)
    print("check against the source: " + ("no column differs more than chance explains" if not odd else "differences, look at them"))
    for o in odd:
        print(f"  {o}")


if __name__ == "__main__":
    main()
