# 21 · SQL queries

```bash
python -m consultas_sql.informe                        # all queries
python -m consultas_sql.informe 03_clientes_inactivos --corte 2026-05-31
```

No Django and nothing to install: it uses `sqlite3` and generates reproducible fictional data.

| Query | Business question | Technique |
|---|---|---|
| 01 | How is revenue trending? | Recursive CTE, `LAG`, running total |
| 02 | What sells best in each category? | `RANK` with `PARTITION BY` |
| 03 | Who stopped buying? | `HAVING`, dates, parameters |
| 04 | Do customers come back? | Cohorts, `FIRST_VALUE` |
| 05 | Which customers does the business depend on? | ABC analysis with window functions |

In the retention query, a month with no active customers produces no row.
Each query has a test with a small dataset and a hand-calculated result.
