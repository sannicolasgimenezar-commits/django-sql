# 21 · Consultas SQL

```bash
python -m consultas_sql.informe                        # todas
python -m consultas_sql.informe 03_clientes_inactivos --corte 2026-05-31
```

No necesita Django ni instalar nada: usa `sqlite3` y genera datos ficticios repetibles.

| Consulta | Pregunta de negocio | Técnica |
|---|---|---|
| 01 | ¿Cómo viene la facturación? | CTE recursiva, `LAG`, suma acumulada |
| 02 | ¿Qué se vende más en cada rubro? | `RANK` con `PARTITION BY` |
| 03 | ¿Quién dejó de comprar? | `HAVING`, fechas, parámetros |
| 04 | ¿Los clientes vuelven? | Cohortes, `FIRST_VALUE` |
| 05 | ¿De quiénes depende el negocio? | Análisis ABC con ventanas |

En la retención, un mes sin ningún cliente activo no genera fila.
Cada consulta tiene una prueba con pocos datos y resultado calculado a mano.
