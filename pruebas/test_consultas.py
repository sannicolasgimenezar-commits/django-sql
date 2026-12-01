"""Cada consulta se prueba con datos mínimos donde el resultado se calcula a mano."""

import sqlite3

import pytest

from consultas_sql.informe import conectar, consultar, main, nombres, sembrar, tabla


@pytest.fixture
def base():
    b = conectar()
    b.execute("INSERT INTO productos VALUES (1, 'A', 'R'), (2, 'B', 'R'), (3, 'C', 'R'), (4, 'D', 'R')")
    b.execute("INSERT INTO clientes VALUES (1, 'Uno', 'Z', '2026-01-01'), (2, 'Dos', 'Z', '2026-01-01'),"
              " (3, 'Tres', 'Z', '2026-01-01')")
    yield b
    b.close()


def pedido(base, cliente, fecha, renglones, estado="entregado"):
    n = base.execute("INSERT INTO pedidos (cliente_id, fecha, estado) VALUES (?, ?, ?)",
                     (cliente, fecha, estado)).lastrowid
    base.executemany("INSERT INTO renglones VALUES (?, ?, ?, ?)", [(n, *r) for r in renglones])


def test_mensual_incluye_meses_vacios_e_ignora_anulados(base):
    pedido(base, 1, "2026-01-10", [(1, 2, 100)])
    pedido(base, 1, "2026-01-11", [(1, 99, 100)], "anulado")
    pedido(base, 1, "2026-03-05", [(1, 1, 300)])
    filas = consultar(base, "01_facturacion_mensual")
    assert [(f["mes"], f["total"], f["variacion_pct"], f["acumulado"]) for f in filas] == [
        ("2026-01", 200, None, 200), ("2026-02", 0, -100.0, 200), ("2026-03", 300, None, 500)]


def test_mejores_por_rubro_respeta_empates(base):
    pedido(base, 1, "2026-01-10", [(1, 1, 500), (2, 1, 300), (3, 1, 300), (4, 1, 100)])
    filas = consultar(base, "02_mejores_productos_por_rubro")
    assert [(f["producto"], f["puesto"]) for f in filas] == [("A", 1), ("B", 2), ("C", 2)]


def test_inactivos_usa_el_corte_y_el_limite_es_estricto(base):
    pedido(base, 1, "2026-01-01", [(1, 1, 100)])
    pedido(base, 2, "2026-03-02", [(1, 1, 100)])  # exactamente 60 días antes del corte
    filas = consultar(base, "03_clientes_inactivos", "2026-05-01")
    assert [(f["nombre"], f["dias_sin_comprar"]) for f in filas] == [("Uno", 120)]


def test_cohortes_cruzando_el_año(base):
    pedido(base, 1, "2025-12-01", [(1, 1, 100)])
    pedido(base, 2, "2025-12-02", [(1, 1, 100)])
    pedido(base, 1, "2026-01-15", [(1, 1, 100)])
    pedido(base, 1, "2026-01-20", [(1, 1, 100)])  # dos compras en el mes cuentan una vez
    filas = consultar(base, "04_retencion_por_cohorte")
    assert [(f["cohorte"], f["meses_despues"], f["activos"], f["retencion_pct"]) for f in filas] == [
        ("2025-12", 0, 2, 100.0), ("2025-12", 1, 1, 50.0)]


def test_clasificacion_abc(base):
    for cliente, precio in [(1, 800), (2, 150), (3, 50)]:
        pedido(base, cliente, "2026-01-01", [(1, 1, precio)])
    assert [f["clase"] for f in consultar(base, "05_concentracion_de_clientes")] == ["A", "B", "C"]


def test_el_esquema_rechaza_datos_invalidos(base):
    with pytest.raises(sqlite3.IntegrityError):
        pedido(base, 99, "2026-01-01", [])
    with pytest.raises(sqlite3.IntegrityError):
        pedido(base, 1, "2026-01-01", [(1, 0, 100)])


def test_todas_corren_con_datos_de_ejemplo_y_son_repetibles():
    una, otra = conectar(), conectar()
    sembrar(una)
    sembrar(otra)
    for nombre in nombres():
        filas = consultar(una, nombre)
        assert filas, nombre
        assert filas == consultar(otra, nombre)
    # La suma por cliente tiene que coincidir con la suma por mes.
    assert sum(f["total"] for f in consultar(una, "05_concentracion_de_clientes")) == sum(
        f["total"] for f in consultar(una, "01_facturacion_mensual"))


def test_salida_en_consola(capsys):
    main(["01_facturacion_mensual"])
    assert "2026-01" in capsys.readouterr().out
    assert tabla([]) == "(sin resultados)"
    assert "$ 1.234,05" in tabla([{"total": 123405}])
