from datetime import timedelta

import pytest
from django.utils import timezone

from enlaces.models import Enlace

pytestmark = pytest.mark.django_db


def test_crea_redirige_y_cuenta(personal, enviar):
    r = enviar(personal, "/api/enlaces/", {"destino": "https://www.djangoproject.com/", "codigo": "Django"})
    assert r.status_code == 201 and r.json()["url"].endswith("/e/django")
    for _ in range(3):
        salto = personal.get("/e/django")
    assert salto.status_code == 302 and salto["Location"] == "https://www.djangoproject.com/"
    personal.head("/e/django")  # las comprobaciones HEAD no cuentan
    assert personal.get("/api/enlaces/django/estadisticas/").json()["total"] == 3


def test_codigo_aleatorio_y_repetido(personal, enviar):
    codigo = enviar(personal, "/api/enlaces/", {"destino": "https://a.com/x"}).json()["codigo"]
    assert len(codigo) == 6 and not set(codigo) & set("01oil")
    assert enviar(personal, "/api/enlaces/", {"destino": "https://a.com", "codigo": codigo}).status_code == 409


@pytest.mark.parametrize("datos", [
    {"destino": "javascript:alert(1)"},
    {"destino": "ftp://a.com"},
    {"destino": "https://usuario:clave@a.com"},
    {"destino": "http://testserver/e/otro"},
    {"destino": "https://a.com", "codigo": "con espacio"},
    {"destino": "https://a.com", "dias": 0},
    {"destino": "https://a.com", "dias": True},
])
def test_rechaza_entradas_peligrosas(personal, enviar, datos):
    assert enviar(personal, "/api/enlaces/", datos).status_code == 400
    assert not Enlace.objects.exists()


def test_vencido_e_inexistente(client):
    Enlace.objects.create(codigo="viejo", destino="https://a.com", vence=timezone.now() - timedelta(seconds=1))
    assert client.get("/e/viejo").status_code == 410
    assert client.get("/e/nada").status_code == 404
    assert client.post("/e/viejo").status_code == 405
    assert client.get("/api/enlaces/viejo/estadisticas/").status_code == 403
