---
tags: [sampling]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

I have a delta table with 40 million rows, one row per customer and month, about 2 million customers. The default rate is around 1.5%. I want to fit a logistic regression with about 20 variables on a sample. A colleague says that 385 rows are enough (Cochran, 95%, 5% margin of error). Right now I use df.limit(10000). Please give me the PySpark code to draw the sample with the right size.
