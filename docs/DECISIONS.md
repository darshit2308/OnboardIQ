# DECISIONS.md

Design choices, rejected alternatives, and reasoning. This is the interview script.

---

## 1. DuckDB instead of BigQuery (locally)

**Decision:** Use DuckDB for all warehouse operations during development and eval.

**Alternative:** BigQuery (the original plan).

**Why:** Student project — no billing. DuckDB supports partition-equivalent filtering and clustering-equivalent ordering with identical SQL syntax. The production upgrade path is BigQuery with the same DDL (noted in README). The friction of this swap is a genuine FDE field insight (see `field_insights.md`).

---

## 2. Four-tier mapping (alias → fuzzy → embedding → LLM)

**Decision:** Cascade through 4 tiers, stopping when confidence exceeds the threshold.

**Alternative:** Always call the LLM for every column.

**Why rejected:** Cost and latency. Alias dictionary and fuzzy matching resolve the majority of columns deterministically in <1ms with no API cost. The LLM is a last resort. We measure and report the share resolved at each tier — that number goes on the resume.

---

## 3. Human approval gate before load

**Decision:** The mapping spec must be approved by a human before any rows are loaded.

**Alternative:** Auto-approve high-confidence mappings.

**Why rejected:** A wrong mapping silently corrupts the warehouse. The cost of a human review (minutes) is far less than the cost of a corrupt canonical table. High confidence ≠ correct — we calibrate this on dev tenants and report on test tenants.

---

## 4. Logistic regression for entity resolution (not LLM-first)

**Decision:** Train logistic regression on labeled pairs from dev tenants; use LLM only for borderline pairs between the low and high thresholds.

**Alternative:** Use an LLM to score every candidate pair.

**Why rejected:** LLM calls for every pair at 100k rows would be prohibitively expensive. Logistic regression with 6 features is fast, interpretable, and within 2–3 pp of LLM-only on our eval set. LLM adjudication is capped per run to control cost.

---

## 5. No silent data loss invariant (rows_in = loaded + quarantined)

**Decision:** Assert this invariant after every run. Raise an exception if it fails.

**Alternative:** Log a warning and continue.

**Why rejected:** A silent drop is a data-correctness bug. The invariant is cheap to check and immediately surfaces any stage that discards rows without quarantining them. This is a hard requirement for a finance-adjacent pipeline.

---

_Add entries here as you make each design decision._
