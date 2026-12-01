import pytest
from django.db import IntegrityError

from inventario.models import Articulo, Movimiento

pytestmark = pytest.mark.django_db
BASE = "/inventario/api/articulos/"


def crear(personal, enviar, sku="a-1"):
    return enviar(personal, BASE, {"sku": sku, "nombre": "Azúcar", "minimo": 2})


def test_alta_y_sku_unico(personal, enviar):
    creado = crear(personal, enviar).json()
    assert creado.pop("id") == Articulo.objects.get().id
    assert creado == {"sku": "A-1", "nombre": "Azúcar", "minimo": 2, "stock": 0, "bajo": True}
    assert crear(personal, enviar, "A-1").status_code == 400
    assert enviar(personal, BASE, {"sku": "b", "nombre": "x", "minimo": -1}).status_code == 400


def test_el_stock_es_la_suma_de_movimientos(personal, enviar):
    ruta = f"{BASE}{crear(personal, enviar).json()['id']}/movimientos/"
    assert enviar(personal, ruta, {"cantidad": 10, "nota": "compra"}).json() == {"stock": 10}
    assert enviar(personal, ruta, {"cantidad": -4}).json() == {"stock": 6}
    rechazo = enviar(personal, ruta, {"cantidad": -7})
    assert rechazo.status_code == 409 and "quedan 6" in rechazo.json()["error"]
    assert enviar(personal, ruta, {"cantidad": 0}).status_code == 400
    historial = personal.get(ruta).json()["movimientos"]
    assert [m["cantidad"] for m in historial] == [-4, 10]
    assert personal.get(BASE).json()["articulos"][0]["stock"] == 6


def test_publico_solo_lee_el_listado(client):
    a = Articulo.objects.create(sku="X", nombre="x")
    assert client.get(BASE).status_code == 200
    assert client.get(f"{BASE}{a.id}/movimientos/").status_code == 403
    assert client.post(BASE, "{}", content_type="application/json").status_code == 401
    assert client.get("/inventario/api/sesion/").json() == {"usuario": None, "puede_editar": False}


def test_la_base_rechaza_movimientos_en_cero(admin_user):
    a = Articulo.objects.create(sku="X", nombre="x")
    with pytest.raises(IntegrityError):
        Movimiento.objects.create(articulo=a, cantidad=0, usuario=admin_user)
