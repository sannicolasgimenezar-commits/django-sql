from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from threading import Barrier

import pytest
from django.db import IntegrityError, connection, connections
from django.test import Client

from biblioteca import servicios
from biblioteca.models import Libro, Prestamo
from config.api import Conflicto

pytestmark = pytest.mark.django_db
HOY = date(2026, 3, 1)


def libro(n=1, copias=1):
    b = Libro.objects.create(titulo=f"Libro {n}", autor="Autora", isbn=f"{n:013d}")
    for i in range(copias):
        b.ejemplares.create(codigo=f"L{n}-{i}")
    return b


def test_presta_hasta_agotar_ejemplares():
    b = libro(copias=2)
    assert servicios.prestar(b, "Ana", HOY).vence == date(2026, 3, 15)
    servicios.prestar(b, "Beto", HOY)
    with pytest.raises(Conflicto, match="disponibles"):
        servicios.prestar(b, "Caro", HOY)


def test_limites_del_socio():
    for n in range(1, 4):
        servicios.prestar(libro(n), "Ana", HOY)
    with pytest.raises(Conflicto, match="ya tiene 3"):
        servicios.prestar(libro(4), "ana", HOY)
    with pytest.raises(Conflicto, match="vencidos"):
        servicios.prestar(libro(5), "Ana", HOY + timedelta(days=15))


def test_la_base_impide_dos_prestamos_abiertos():
    p = servicios.prestar(libro(), "Ana", HOY)
    with pytest.raises(IntegrityError):
        Prestamo.objects.create(ejemplar=p.ejemplar, socio="x", desde=HOY, vence=HOY)


def test_devolucion_y_multa():
    p = servicios.prestar(libro(), "Ana", HOY)
    assert servicios.multa(p, p.vence) == 0
    devuelto = servicios.devolver(p.id, p.vence + timedelta(days=3))
    assert servicios.multa(devuelto, date(2030, 1, 1)) == Decimal("450.00")
    with pytest.raises(Conflicto):
        servicios.devolver(p.id, HOY)


def test_listado_busca_y_cuenta_disponibles(client):
    b = libro(1, copias=3)
    libro(2)
    servicios.prestar(b, "Ana", HOY)
    datos = client.get("/api/biblioteca/libros/?q=libro 1").json()
    assert datos["total"] == 1 and datos["libros"][0]["disponibles"] == 2


def test_el_listado_no_crece_en_consultas(client, django_assert_num_queries):
    for n in range(1, 11):
        libro(n)
    with django_assert_num_queries(2):
        client.get("/api/biblioteca/libros/")


def test_escribir_exige_personal_y_csrf(client, django_user_model, enviar):
    b = libro()
    ruta = f"/api/biblioteca/libros/{b.id}/prestar/"
    assert enviar(client, ruta, {"socio": "Ana"}).status_code == 401
    client.force_login(django_user_model.objects.create_user("comun"))
    assert enviar(client, ruta, {"socio": "Ana"}).status_code == 403
    estricto = Client(enforce_csrf_checks=True)
    estricto.force_login(django_user_model.objects.create_user("jefa", is_staff=True))
    assert enviar(estricto, ruta, {"socio": "Ana"}).status_code == 403
    assert client.get("/api/biblioteca/prestamos/vencidos/").status_code == 403


def test_api_completa(personal, enviar):
    nuevo = {"titulo": "Rayuela", "autor": "Cortázar", "isbn": "9780000000001"}
    r = enviar(personal, "/api/biblioteca/libros/", nuevo)
    assert r.status_code == 201
    assert enviar(personal, "/api/biblioteca/libros/", nuevo).status_code == 400  # ISBN repetido
    assert enviar(personal, "/api/biblioteca/libros/", {**nuevo, "isbn": "abc"}).status_code == 400
    ruta = f"/api/biblioteca/libros/{r.json()['id']}/prestar/"
    assert enviar(personal, ruta, {"socio": "Ana"}).status_code == 409
    assert enviar(personal, ruta, {}).status_code == 400
    assert personal.post(ruta, "{mal", content_type="application/json").status_code == 400
    assert enviar(personal, "/api/biblioteca/libros/999/prestar/", {"socio": "A"}).status_code == 404
    assert personal.delete("/api/biblioteca/libros/").status_code == 405


@pytest.mark.django_db(transaction=True)
@pytest.mark.skipif("sqlite" in connection.settings_dict["ENGINE"], reason="requiere bloqueo de filas (PostgreSQL)")
def test_pedidos_simultaneos_no_superan_el_tope():
    # Varias rondas: una condición de carrera puede no aparecer al primer intento.
    for ronda in range(5):
        libros = [libro(ronda * 10 + n) for n in range(1, 9)]
        largada = Barrier(len(libros))

        def intentar(n, b, socio=f"Socia {ronda}", largada=largada):
            try:
                largada.wait(timeout=10)
                # Mayúsculas distintas: sigue siendo la misma persona.
                servicios.prestar(b, socio.upper() if n % 2 else socio, HOY)
                return "prestado"
            except Conflicto:
                return "rechazado"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(len(libros)) as hilos:
            resultados = list(hilos.map(intentar, range(len(libros)), libros))
        assert resultados.count("prestado") == servicios.MAXIMO_POR_SOCIO
        assert Prestamo.objects.filter(socio__iexact=f"Socia {ronda}").count() == servicios.MAXIMO_POR_SOCIO
