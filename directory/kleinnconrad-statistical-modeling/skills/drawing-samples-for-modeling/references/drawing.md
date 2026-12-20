# Drawing the sample

## Contents
- [Why LIMIT is not a sample](#why-limit-is-not-a-sample)
- [pandas](#pandas)
- [Spark and Databricks](#spark-and-databricks)
- [SQL](#sql)
- [Reproducibility](#reproducibility)
- [Checking the sample](#checking-the-sample)

## Why LIMIT is not a sample

`LIMIT n`, `head(n)` and `SELECT TOP n` return the rows that are found first. Which ones depends on the files and the write order,
so they are often all from one day, one load or one region.

## pandas

`df.sample(n=385, random_state=42)` is a simple random sample with an exact size. Sort the result by its old order, add
the weight (rows in the source / rows in the sample) and record source, rows, method, seed and date next to the file.

## Spark and Databricks

`df.sample(fraction=n/N)` keeps each row with this probability (Bernoulli sampling). The size varies by about the square root of n, and
about half of all runs return fewer rows than needed.

An exact size needs two steps:

1. Raise the fraction so that the expected number m satisfies m - 4 √m = n. For n = 385 this is m = 472. Fewer than n rows then have a
   probability below 1 in 10,000.
2. Put the rows of the first step in random order and keep n of them. Only this small part is sorted, not the table.

The result is a simple random sample without replacement, which is what Cochran's formula assumes. Practical points:

- Write to a new table with `mode("errorifexists")`, never over the source.
- Count the written rows and stop if there are fewer than n.
- `sample()` reads the whole table. `count()` on a Delta table usually comes from the metadata.
- Pass the size from a first task to the second as a task value, if size and sample are separate tasks of a job.
- `sampleBy` (strata) is also Bernoulli: the sizes per stratum vary.
- **One row per entity:** give each entity a random period by a hash of its key, and keep its row if there is one in this period.
- **Rare events:** keep all rows with the event, and of the others those whose hash of the key is below the share you need. Weight of a non-event: 1 / share. Correction of the
  intercept: ln(share).
- **Use a different hash for each purpose,** for example the key together with the word "test", "period" or "non-event". With the same hash for the
  test customers and for the non-events, one choice removes the other: in a trial no non-event was left.
- A hash of the key (`xxhash64`) returns the same rows after `OPTIMIZE` and on another cluster, `rand(seed)` does not.
- Keeping all events on a table with many rows per customer keeps many event rows per customer. Reduce it to one row
  per customer first.

## SQL

| System | Statement | Remark |
|:---|:---|:---|
| Databricks | `SELECT * FROM t TABLESAMPLE (0.5 PERCENT) REPEATABLE (42)` | Size varies. `TABLESAMPLE (n ROWS)` is not random |
| PostgreSQL | `... TABLESAMPLE BERNOULLI (0.5) REPEATABLE (42)` | `SYSTEM` takes whole pages and is not a random sample of rows |
| BigQuery | `... WHERE RAND() < 0.005` | `TABLESAMPLE SYSTEM` takes whole blocks |
| Any | `ORDER BY random() LIMIT n` | Exact and random, but sorts the whole table |

Exact and fast: take a slightly larger share first, then `ORDER BY random() LIMIT n` on it.

**A sample that stays the same when the table grows:** choose by a hash of the key, for example `WHERE pmod(xxhash64(customer_id), 1000) < 5` in
Databricks. The same customers are in the sample every day, and it works for several tables with the same key.

## Reproducibility

Record the source with its version (`DESCRIBE HISTORY` for Delta), the number of rows, method, seed and date. In Spark the same seed gives the
same sample only as long as the files of the table are unchanged: `OPTIMIZE`, new data or another cluster size change it. If the
sample matters, keep the sample, not the seed.

## Checking the sample

Compare the shares of the main categories and the means of the main figures with the source, with the weights. The source is the
table from which the rows were drawn, after choosing the period and one row per entity. Standard error of a weighted mean: standard deviation / √n_eff, with n_eff = (sum of the
weights)² / sum of the squared weights. Look at columns that differ by more than 4 standard errors. One of many columns at 2 or 3 is normal.

Do not draw again until the sample "looks good": this is a choice, not chance. If a characteristic has to fit exactly, use it as a stratum.

A good match shows that the drawing worked. It does not show that the table represents the population you want to talk about: customers who
left may have been deleted long ago.
