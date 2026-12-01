from concurrent.futures import ThreadPoolExecutor

import pytest
from django.core.exceptions import ValidationError
from django.db import connection, connections

from config.api import Conflicto
from inscripciones.models import Curso
from inscripciones.servicios import dar_de_baja, inscribir


@pytest.fixture
def curso(db):
    return Curso.objects.create(nombre="SQL desde cero", cupo=2)


def test_cupo_y_lista_de_espera(curso):
    estados = [inscribir(curso.id, f"{n}@mail.com").estado for n in "abcd"]
    assert estados == ["confirmada", "confirmada", "espera", "espera"]


def test_la_baja_promueve_al_primero_en_espera(curso):
    for n in "abcd":
        inscribir(curso.id, f"{n}@mail.com")
    assert dar_de_baja(curso.id, "A@mail.com").email == "c@mail.com"
    assert dar_de_baja(curso.id, "d@mail.com") is None  # estaba en espera


def test_correo_unico_sin_importar_mayusculas_y_reinscripcion(curso):
    inscribir(curso.id, "ana@mail.com")
    with pytest.raises(Conflicto):
        inscribir(curso.id, " ANA@mail.com ")
    dar_de_baja(curso.id, "ana@mail.com")
    assert inscribir(curso.id, "ana@mail.com").estado == "confirmada"
    with pytest.raises(ValidationError):
        inscribir(curso.id, "no-es-correo")
    with pytest.raises(Conflicto):
        dar_de_baja(curso.id, "nadie@mail.com")


def test_api(curso, client, personal, enviar):
    ruta = f"/api/cursos/{curso.id}/"
    assert enviar(personal, ruta + "inscribir/", {"email": "a@mail.com"}).status_code == 201
    assert personal.get("/api/cursos/").json()["cursos"][0]["libres"] == 1
    assert enviar(personal, ruta + "baja/", {"email": "a@mail.com"}).json() == {"promovida": None}
    assert enviar(personal, "/api/cursos/999/inscribir/", {"email": "a@mail.com"}).status_code == 404


@pytest.mark.django_db(transaction=True)
@pytest.mark.skipif("sqlite" in connection.settings_dict["ENGINE"], reason="requiere bloqueo de filas (PostgreSQL)")
def test_concurrencia_no_sobrevende():
    curso = Curso.objects.create(nombre="Concurrencia", cupo=3)

    def intentar(n):
        try:
            return inscribir(curso.id, f"p{n}@mail.com").estado
        finally:
            connections.close_all()

    with ThreadPoolExecutor(8) as hilos:
        estados = list(hilos.map(intentar, range(12)))
    assert estados.count("confirmada") == 3
