import threading
import time
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client
from django.utils import timezone

from monitoreo import servicios
from monitoreo.models import Chequeo, Incidente, Sitio
from monitoreo.servicios import Resultado, medir, registrar, validar_url

pytestmark = pytest.mark.django_db
BIEN, MAL = Resultado(True, 200, 20), Resultado(False, 503, 30, "HTTP 503")


class Manejador(BaseHTTPRequestHandler):
    visitas: list[str] = []

    def do_GET(self):
        Manejador.visitas.append(self.path)
        if self.path == "/lento":
            time.sleep(0.4)
        codigo = {"/ok": 200, "/caido": 503, "/redireccion": 302}.get(self.path, 404)
        self.send_response(codigo)
        if codigo == 302:
            self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
        self.end_headers()

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def servidor():
    http = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{http.server_port}"
    http.shutdown()


@pytest.fixture
def privadas(settings):
    settings.MONITOREO_PERMITIR_PRIVADAS = True


@pytest.mark.parametrize("url", [
    "http://127.0.0.1/", "http://localhost:8000/", "http://169.254.169.254/latest/meta-data/", "http://10.0.0.5/",
    "http://192.168.1.1/", "http://[::1]/", "http://[::ffff:127.0.0.1]/", "http://0.0.0.0/",
])
def test_rechaza_direcciones_privadas(url):
    with pytest.raises(ValidationError, match="privada"):
        validar_url(url)


@pytest.mark.parametrize("url", ["ftp://example.com/", "javascript:alert(1)", "http://u:clave@example.com/", "http://"])
def test_rechaza_esquemas_y_credenciales(url):
    with pytest.raises(ValidationError):
        validar_url(url)


def test_acepta_direcciones_publicas():
    validar_url("http://8.8.8.8/")
    validar_url("https://[2001:4860:4860::8888]/")


def test_medir_no_toca_la_red_privada(servidor):
    Manejador.visitas.clear()
    r = medir(servidor + "/ok")
    assert not r.ok and "privada" in r.error and Manejador.visitas == []


def test_medir_respuestas(servidor, privadas):
    bueno = medir(servidor + "/ok")
    assert (bueno.ok, bueno.estado_http, bueno.error) == (True, 200, "") and bueno.ms >= 0
    caido = medir(servidor + "/caido")
    assert (caido.ok, caido.estado_http, caido.error) == (False, 503, "HTTP 503")
    assert medir(servidor + "/nada").estado_http == 404
    assert not medir(servidor + "/lento", timeout=0.05).ok
    assert not medir("http://127.0.0.1:1/").ok


def test_no_sigue_redirecciones(servidor, privadas):
    Manejador.visitas.clear()
    r = medir(servidor + "/redireccion")
    assert r.estado_http == 302 and Manejador.visitas == ["/redireccion"]


def test_incidente_se_abre_al_repetirse_y_se_cierra_al_volver():
    sitio = Sitio.objects.create(nombre="Web", url="https://example.com")
    t0 = timezone.now().replace(microsecond=0)
    registrar(sitio, MAL, t0)
    assert not Incidente.objects.exists()
    registrar(sitio, MAL, t0 + timedelta(minutes=1))
    incidente = Incidente.objects.get()
    assert incidente.desde == t0 and incidente.hasta is None
    registrar(sitio, MAL, t0 + timedelta(minutes=2))
    assert Incidente.objects.count() == 1
    registrar(sitio, BIEN, t0 + timedelta(minutes=3))
    incidente.refresh_from_db()
    assert incidente.hasta == t0 + timedelta(minutes=3)


def test_un_fallo_aislado_no_abre_incidente():
    sitio = Sitio.objects.create(nombre="Web", url="https://example.com")
    t0 = timezone.now()
    for minuto, resultado in enumerate([MAL, BIEN, MAL]):
        registrar(sitio, resultado, t0 + timedelta(minutes=minuto))
    assert not Incidente.objects.exists()


def test_ronda_respeta_el_intervalo(monkeypatch):
    monkeypatch.setattr(servicios, "medir", lambda url, timeout=10: BIEN)
    ahora = timezone.now()
    reciente = Sitio.objects.create(nombre="Reciente", url="https://a.com", intervalo=60)
    Sitio.objects.create(nombre="Nuevo", url="https://b.com")
    Sitio.objects.create(nombre="Apagado", url="https://c.com", activo=False)
    Chequeo.objects.create(sitio=reciente, momento=ahora - timedelta(seconds=10), ok=True)
    assert servicios.ejecutar_ronda(ahora) == 1
    assert servicios.ejecutar_ronda(ahora + timedelta(seconds=61)) == 2


def test_disponibilidad_y_consultas_constantes(django_assert_num_queries):
    ahora = timezone.now()
    for n in range(5):
        sitio = Sitio.objects.create(nombre=f"Sitio {n}", url="https://example.com")
        for horas, ok in [(1, True), (2, True), (3, True), (4, False), (24 * 10, True), (24 * 40, False)]:
            Chequeo.objects.create(sitio=sitio, momento=ahora - timedelta(hours=horas), ok=ok, ms=100 if ok else None)
    with django_assert_num_queries(1):
        filas = servicios.estado_general(ahora)
    assert [f["nombre"] for f in filas] == [f"Sitio {n}" for n in range(5)]
    assert filas[0] == {"nombre": "Sitio 0", "estado": "operativo",
                        "disponibilidad_24h": 75.0, "disponibilidad_30d": 80.0, "ms_medio": 100}


def test_estados():
    ahora = timezone.now()
    nuevo = Sitio.objects.create(nombre="A nuevo", url="https://a.com")
    falla = Sitio.objects.create(nombre="B falla", url="https://b.com")
    caido = Sitio.objects.create(nombre="C caido", url="https://c.com")
    Chequeo.objects.create(sitio=falla, momento=ahora, ok=False)
    Chequeo.objects.create(sitio=caido, momento=ahora, ok=False)
    Incidente.objects.create(sitio=caido, desde=ahora)
    Sitio.objects.create(nombre="D apagado", url="https://d.com", activo=False)
    assert [(f["nombre"], f["estado"]) for f in servicios.estado_general(ahora)] == [
        (nuevo.nombre, "sin_datos"), (falla.nombre, "con_fallas"), (caido.nombre, "caido")]


def test_pagina_publica_escapa_y_no_muestra_direcciones(client):
    sitio = Sitio.objects.create(nombre="<script>alert(1)</script>", url="https://secreto.example.com/panel")
    Chequeo.objects.create(sitio=sitio, momento=timezone.now(), ok=True, ms=40)
    html = client.get("/estado/").content.decode()
    assert "<script>alert" not in html and "&lt;script&gt;" in html
    assert "secreto.example.com" not in html and "Todos los servicios funcionan" in html
    assert client.post("/estado/").status_code == 405


def test_pagina_vacia_y_con_problemas(client):
    assert "Todavía no hay sitios" in client.get("/estado/").content.decode()
    sitio = Sitio.objects.create(nombre="Caído", url="https://example.com")
    Incidente.objects.create(sitio=sitio, desde=timezone.now(), motivo="HTTP 503")
    html = client.get("/estado/").content.decode()
    assert "Hay servicios con problemas" in html and "Sigue abierto" in html


def test_api_publica_de_estado(client):
    sitio = Sitio.objects.create(nombre="Web", url="https://example.com")
    Chequeo.objects.create(sitio=sitio, momento=timezone.now(), ok=True, ms=10)
    datos = client.get("/api/monitoreo/estado/").json()
    assert datos["sitios"][0]["estado"] == "operativo" and datos["incidentes"] == []
    assert "url" not in datos["sitios"][0]


def test_crear_sitio_exige_personal_y_valida(personal, enviar):
    nuevo = {"nombre": "Mi web", "url": "https://8.8.8.8/", "intervalo": 60}
    assert enviar(Client(), "/api/monitoreo/sitios/", nuevo).status_code == 401
    assert enviar(personal, "/api/monitoreo/sitios/", nuevo).status_code == 201
    for malo in [{**nuevo, "url": "http://127.0.0.1/"}, {**nuevo, "intervalo": 5}, {**nuevo, "nombre": ""},
                 {**nuevo, "url": "ftp://8.8.8.8/"}]:
        assert enviar(personal, "/api/monitoreo/sitios/", malo).status_code == 400
    assert Sitio.objects.count() == 1


def test_comando_una_ronda_y_retencion(monkeypatch, capsys):
    monkeypatch.setattr(servicios, "medir", lambda url, timeout=10: BIEN)
    sitio = Sitio.objects.create(nombre="Web", url="https://example.com")
    Chequeo.objects.create(sitio=sitio, momento=timezone.now() - timedelta(days=100), ok=True)
    call_command("monitorear", "--una-vez", "--retencion-dias", "90")
    assert "comprobados: 1, borrados: 1" in capsys.readouterr().out
    assert Chequeo.objects.count() == 1
