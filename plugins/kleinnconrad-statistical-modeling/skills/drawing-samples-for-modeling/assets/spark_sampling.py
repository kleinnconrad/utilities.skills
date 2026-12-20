"""Random samples from Spark and Delta tables. Copy this file into the project; on Databricks, import it from a notebook.

draw_sample is from the repository analytics.demo.cochran.bernoulli (MIT license). Spark's own sample() keeps each row
with a probability, so its size varies: about half of all runs return fewer rows than intended.

One share of a table (size from sample_size.py proportion):
    df = spark.table("catalog.schema.table")
    draw_sample(df, 385, df.count(), seed=42).write.mode("errorifexists").saveAsTable("catalog.schema.table_sample")

Rows for a model, from a table with one row per customer and month. Keep this order:
    train = df.where("month between '2023-01-01' and '2023-12-01'")             # 1. the period
    train = one_row_per_entity(train, "customer_id", "month", seed=42)         # 2. independent rows
    train, correction = keep_events(train, "default_flag", 4, "customer_id", seed=42)   # 3. all events
"""
import math

from pyspark.sql import functions as F


def uniform(key, purpose, seed):
    """Random number from 0 to 1 that depends only on the key. Unlike rand(seed), it does not change with the files of
    the table or the cluster."""
    return F.pmod(F.xxhash64(F.col(key), F.lit(f"{purpose}-{seed}")), F.lit(1_000_000)) / F.lit(1_000_000)


def oversampled_fraction(target_size, population, sigmas=4.0):
    """Fraction whose expected row count m lies 4 standard deviations above the target: m - 4 sqrt(m) = target.

    Fewer rows than the target then have a probability below 1e-4."""
    if target_size <= 0 or population <= 0:
        raise ValueError("target size and population must be greater than 0")
    root = (sigmas + math.sqrt(sigmas ** 2 + 4 * target_size)) / 2
    return min(root ** 2 / population, 1.0)


def draw_sample(df, target_size, population, seed):
    """Exactly min(target_size, population) random rows, without replacement.

    Check the count after writing: if it is below the target, run again with another seed."""
    if target_size <= 0:
        raise ValueError("target size must be greater than 0")
    if target_size >= population:
        return df
    return (df.sample(withReplacement=False, fraction=oversampled_fraction(target_size, population), seed=seed)
            .orderBy(F.rand(seed))
            .limit(target_size))


def draw_entities(df, entity, target_size, seed):
    """All rows of target_size random entities (customers, devices)."""
    ids = df.select(entity).where(F.col(entity).isNotNull()).distinct()
    return df.join(draw_sample(ids, target_size, ids.count(), seed), on=entity, how="inner")


def one_row_per_entity(df, entity, period, seed):
    """At most one row per entity: each entity gets one random period and keeps its row if it has one there.

    Every row has the same chance, 1 / number of periods. Taking a random row of each entity instead would prefer entities
    with few rows. Those who defaulted or left have few rows, so the event rate would rise."""
    periods = [r[0] for r in df.select(period).where(F.col(period).isNotNull()).distinct().orderBy(period).collect()]
    if not periods:
        raise ValueError("no periods in the table")
    pick = F.floor(uniform(entity, "period", seed) * len(periods)).cast("int")
    return df.where(F.col(entity).isNotNull() & (F.col(period) == F.array(*[F.lit(p) for p in periods])[pick]))


def keep_events(df, target, ratio, key, seed):
    """All rows with target = 1 and about ratio non-events per event, chosen by the key.

    Returns the sample with a column sample_weight, and the correction: fit without weights and add it to the intercept,
    or fit with the weights. Never both. Rows without an outcome must be removed before."""
    counts = {r[target]: r["count"] for r in df.groupBy(target).count().collect()}
    if set(counts) != {0, 1}:
        raise ValueError(f"{target} must contain 0 and 1 and nothing else, found {sorted(map(str, counts))}")
    share = min(1.0, counts[1] * ratio / counts[0])
    sample = (df.where((F.col(target) == 1) | (uniform(key, "non-event", seed) < share))
              .withColumn("sample_weight", F.when(F.col(target) == 1, 1.0).otherwise(1.0 / share)))
    return sample, math.log(share)
