---
tags: [modeling]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

churn.csv has quarterly snapshots of our customers. churned_90d says whether the customer left within 90 days after snapshot_date. Build me a logistic regression that predicts churn. Marketing can call about 10% of the customers each quarter. Is the model any good, and what should I tell them?

Input files: churn.csv
