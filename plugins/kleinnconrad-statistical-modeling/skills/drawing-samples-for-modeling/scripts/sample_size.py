"""Sample size for three different questions. They need different formulas, so choose the question first.

    proportion   "How large is the share of X?"                  Cochran, with finite population correction
    model        "How many rows does a logistic regression need?" Riley et al. (2019) and events per parameter
    compare      "Do two groups differ?"                          two proportions with a power

Needs Python 3.12 or newer, no packages.

Usage:
    python sample_size.py proportion --error 0.05 --confidence 95 --population 1000
    python sample_size.py model --event-rate 0.05 --parameters 12 --auc 0.70
    python sample_size.py compare --base 0.10 --other 0.12 --power 80

Rates, errors and proportions are shares between 0 and 1: --error 0.05 means 5 percentage points. Confidence and power
are percentages. --design-effect enlarges the size if rows belong together (several rows per customer, clusters).
"""
import argparse
import math
from statistics import NormalDist

Z = NormalDist()


def share(text):
    v = float(text)
    if not 0 < v < 1:
        raise argparse.ArgumentTypeError(f"{text} must lie between 0 and 1")
    return v


def percent(text):
    v = float(text)
    if not 50 < v < 100:
        raise argparse.ArgumentTypeError(f"{text} must be a percentage between 50 and 100, for example 95")
    return v


def cochran(error, p, confidence, population=None, design=1.0):
    """Rows to estimate a proportion within +- error. Never more than the population."""
    z = Z.inv_cdf(0.5 + confidence / 200)
    n0 = z * z * p * (1 - p) / error ** 2 * design
    if population is None:
        return math.ceil(n0 - 1e-9)
    return min(math.ceil(n0 / (1 + (n0 - 1) / population) - 1e-9), population)


def r2_from_auc(auc, rate):
    """Cox-Snell R2 that belongs to an AUC and an event rate, if the linear predictor is normal in both classes.

    Integrated numerically. A simulation with 40,000 rows was several percent off for rare events."""
    d = math.sqrt(2) * Z.inv_cdf(auc)                    # distance of the two classes in standard deviations
    logit = math.log(rate / (1 - rate))
    null = rate * math.log(rate) + (1 - rate) * math.log(1 - rate)
    step, total = 0.001, 0.0
    for i in range(round((16 + d) / step)):
        x = -8 + i * step
        z = logit + d * (x - d / 2)
        total += step * (-rate * Z.pdf(x - d) * math.log1p(math.exp(-z)) - (1 - rate) * Z.pdf(x) * math.log1p(math.exp(z)))
    return 1 - math.exp(2 * (null - total))


def rate_margin(rate):
    """5 percentage points as in the paper, less for rare events: a third of the rate."""
    return min(0.05, rate / 3)


def riley(r2, rate, parameters, shrinkage=0.9):
    """The three criteria for a binary outcome: little overfitting, honest fit, exact event rate."""
    n1 = parameters / ((shrinkage - 1) * math.log(1 - r2 / shrinkage))
    r2_max = 1 - (rate ** rate * (1 - rate) ** (1 - rate)) ** 2
    s2 = r2 / (r2 + 0.05 * r2_max)
    n2 = parameters / ((s2 - 1) * math.log(1 - r2 / s2))
    n3 = (1.96 / rate_margin(rate)) ** 2 * rate * (1 - rate)
    return [math.ceil(n) for n in (n1, n2, n3)]


def compare(p1, p2, confidence, power):
    """Rows per group to find a difference of two proportions."""
    za, zb = Z.inv_cdf(0.5 + confidence / 200), Z.inv_cdf(power / 100)
    mean = (p1 + p2) / 2
    root = za * math.sqrt(2 * mean * (1 - mean)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))
    return math.ceil((root / (p1 - p2)) ** 2)


def main():
    ap = argparse.ArgumentParser(description="Sample size for a proportion, a logistic regression or a comparison.")
    sub = ap.add_subparsers(dest="question", required=True)
    a = sub.add_parser("proportion")
    a.add_argument("--error", type=share, required=True, help="margin of error, absolute")
    a.add_argument("--proportion", type=share, default=0.5, help="expected share (default 0.5, the largest sample)")
    a.add_argument("--confidence", type=percent, default=95)
    a.add_argument("--population", type=int, help="rows in the table")
    b = sub.add_parser("model")
    b.add_argument("--event-rate", type=share, required=True)
    b.add_argument("--parameters", type=int, required=True, help="coefficients: categories - 1 per category column")
    g = b.add_mutually_exclusive_group(required=True)
    g.add_argument("--auc", type=share, help="AUC you expect, carefully estimated")
    g.add_argument("--r2", type=share, help="Cox-Snell R2 you expect")
    b.add_argument("--population", type=int, help="rows available")
    c = sub.add_parser("compare")
    c.add_argument("--base", type=share, required=True)
    c.add_argument("--other", type=share, required=True)
    c.add_argument("--confidence", type=percent, default=95)
    c.add_argument("--power", type=percent, default=80)
    for p in (a, b, c):
        p.add_argument("--design-effect", type=float, default=1.0, help="1 + (rows per cluster - 1) x similarity within it")
    args = ap.parse_args()
    if args.design_effect < 1:
        ap.error("--design-effect must be at least 1")

    if args.question == "proportion":
        if args.population is not None and args.population < 1:
            ap.error("--population must be at least 1")
        n = cochran(args.error, args.proportion, args.confidence, args.population, args.design_effect)
        print(f"{n} rows: estimates a share of about {args.proportion:g} within +-{args.error * 100:g} percentage points, "
              f"{args.confidence:g} % confidence")
        if args.population:
            print(f"that is {100 * n / args.population:.3g} % of {args.population} rows")
        print("only valid for a simple random sample, for one share of the whole table. Each subgroup you want to report "
              "needs this size itself")
        if args.proportion * (1 - args.proportion) < 0.09 and args.error >= args.proportion / 2:
            print(f"the margin of error is large compared with a share of {args.proportion:g}: use a smaller --error")
    elif args.question == "model":
        if args.parameters < 1:
            ap.error("--parameters must be at least 1")
        if args.auc is not None and args.auc <= 0.5:
            ap.error("--auc must be above 0.5")
        r2 = args.r2 if args.r2 else r2_from_auc(args.auc, args.event_rate)
        r2_max = 1 - (args.event_rate ** args.event_rate * (1 - args.event_rate) ** (1 - args.event_rate)) ** 2
        if r2 >= min(0.9, r2_max):
            ap.error(f"this R2 is not possible with an event rate of {args.event_rate:g} (maximum {r2_max:.3f})")
        sizes = [math.ceil(n * args.design_effect) for n in riley(r2, args.event_rate, args.parameters)]
        n = max(sizes)
        print(f"expected Cox-Snell R2 {r2:.4f}" + (f" for an AUC of {args.auc:g}" if args.auc else ""))
        for text, v in zip(("coefficients shrink by at most 10 %", "fit in training and reality differ by at most 0.05",
                            f"event rate exact to {rate_margin(args.event_rate) * 100:.2g} percentage points"), sizes):
            print(f"  {v:8d} rows: {text}")
        events = n * args.event_rate
        print(f"{n} training rows with {events:.0f} events, {events / args.parameters:.1f} events per parameter")
        print("plus separate rows for the test: at least 100 events, better 200")
        if args.population and n > args.population:
            print(f"only {args.population} rows are available: fewer parameters, stronger regularization, or no model")
        elif args.event_rate < 0.1:
            print(f"events are rare: keep all of them and draw 3 to 5 non-events each (draw_sample.py --keep-events). The size then "
                  f"follows from the events: at least {math.ceil(events)} in the training rows")
    else:
        if args.base == args.other:
            ap.error("--base and --other must differ")
        n = math.ceil(compare(args.base, args.other, args.confidence, args.power) * args.design_effect)
        print(f"{n} rows per group, {2 * n} in total: finds {args.base:g} against {args.other:g} with {args.power:g} % power at "
              f"{args.confidence:g} % confidence")


if __name__ == "__main__":
    main()
