"""Crea una base de ejemplo y ejecuta las consultas.

Uso:  python -m consultas_sql.informe [nombre_de_consulta] [--corte AAAA-MM-DD]
"""

import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

CARPETA = Path(__file__).parent
CORTE = "2026-06-30"
ZONAS = ["Ciudad", "Godoy Cruz", "Guaymallén", "Maipú", "Luján de Cuyo"]
PRODUCTOS = {
    "Almacén": ["Yerba 1 kg", "Azúcar 1 kg", "Harina 000", "Aceite 900 ml", "Arroz 1 kg"],
    "Bebidas": ["Agua 2 L", "Soda 1,5 L", "Jugo 1 L", "Gaseosa 2,25 L"],
    "Limpieza": ["Lavandina 1 L", "Detergente 750 ml", "Jabón en polvo", "Trapo de piso"],
}


def conectar() -> sqlite3.Connection:
    """Base vacía en memoria con el esquema aplicado."""
    base = sqlite3.connect(":memory:")
    base.row_factory = sqlite3.Row
    base.executescript((CARPETA / "esquema.sql").read_text(encoding="utf-8"))
    return base


def sembrar(base: sqlite3.Connection, semilla: int = 7) -> None:
    """Datos ficticios y repetibles: la misma semilla da la misma base."""
    azar = random.Random(semilla)
    precios = {}
    for rubro, nombres in PRODUCTOS.items():
        for nombre in nombres:
            cursor = base.execute("INSERT INTO productos (nombre, rubro) VALUES (?, ?)", (nombre, rubro))
            precios[cursor.lastrowid] = azar.randrange(60_000, 480_000, 500)
    inicio = date(2026, 1, 1)
    for n in range(1, 41):
        alta = inicio + timedelta(days=azar.randrange(0, 120))
        base.execute("INSERT INTO clientes VALUES (?, ?, ?, ?)",
                     (n, f"Comercio {n:02d}", azar.choice(ZONAS), alta.isoformat()))
        dia = alta
        constancia = azar.choice([9, 16, 30])
        # Algunos clientes dejan de comprar, para que haya algo que detectar.
        fin = date(2026, 6, 30) if azar.random() > 0.25 else alta + timedelta(days=azar.randrange(20, 80))
        while dia <= min(fin, date(2026, 6, 30)):
            estado = "anulado" if azar.random() < 0.05 else "entregado"
            pedido = base.execute("INSERT INTO pedidos (cliente_id, fecha, estado) VALUES (?, ?, ?)",
                                  (n, dia.isoformat(), estado)).lastrowid
            for producto in azar.sample(sorted(precios), azar.randint(1, 5)):
                base.execute("INSERT INTO renglones VALUES (?, ?, ?, ?)",
                             (pedido, producto, azar.randint(1, 24), precios[producto]))
            dia += timedelta(days=azar.randint(constancia - 5, constancia + 7))
    base.commit()


def nombres() -> list[str]:
    return sorted(p.stem for p in (CARPETA / "consultas").glob("*.sql"))


def consultar(base: sqlite3.Connection, nombre: str, corte: str = CORTE) -> list[dict]:
    sql = (CARPETA / "consultas" / f"{nombre}.sql").read_text(encoding="utf-8")
    parametros = {"corte": corte} if ":corte" in sql else {}
    return [dict(fila) for fila in base.execute(sql, parametros)]


def tabla(filas: list[dict]) -> str:
    if not filas:
        return "(sin resultados)"
    columnas = list(filas[0])

    def mostrar(columna, valor):
        if valor is None:
            return "-"
        if columna.startswith("total") or columna == "acumulado":
            entero, centavos = divmod(valor, 100)
            return f"$ {entero:,}".replace(",", ".") + f",{centavos:02d}"
        return str(valor)

    celdas = [columnas] + [[mostrar(c, f[c]) for c in columnas] for f in filas]
    anchos = [max(len(fila[i]) for fila in celdas) for i in range(len(columnas))]
    return "\n".join("  ".join(v.ljust(a) for v, a in zip(fila, anchos, strict=True)).rstrip() for fila in celdas)


def main(argumentos: list[str] | None = None) -> None:
    opciones = argparse.ArgumentParser(description="Consultas de ventas sobre datos de ejemplo.")
    opciones.add_argument("consulta", nargs="?", choices=nombres())
    opciones.add_argument("--corte", default=CORTE, type=lambda t: date.fromisoformat(t).isoformat())
    elegido = opciones.parse_args(argumentos)
    base = conectar()
    sembrar(base)
    for nombre in [elegido.consulta] if elegido.consulta else nombres():
        filas = consultar(base, nombre, elegido.corte)
        print(f"\n== {nombre} ({len(filas)} filas)")
        print(tabla(filas[:12]))
    base.close()


if __name__ == "__main__":
    main()
