import json
import time

import pytest
from django.test import Client

from conduit import jwt
from conduit.models import Articulo, Comentario, Seguimiento

pytestmark = pytest.mark.django_db
CLAVE = "una-clave-larga-123"


def pedir(metodo, ruta, datos=None, token=None):
    extra = {"HTTP_AUTHORIZATION": f"Token {token}"} if token else {}
    cuerpo = json.dumps(datos) if datos is not None else None
    return getattr(Client(), metodo)(ruta, cuerpo, content_type="application/json", **extra)


def registrar(nombre):
    r = pedir("post", "/api/conduit/users", {"username": nombre, "email": f"{nombre}@ejemplo.com", "password": CLAVE})
    assert r.status_code == 201, r.content
    return r.json()["user"]["token"]


def publicar(token, titulo="Mi primer artículo", etiquetas=("django", "sql")):
    r = pedir("post", "/api/conduit/articles", {"article": {
        "title": titulo, "description": "Resumen", "body": "Texto", "tags": list(etiquetas)}}, token)
    assert r.status_code == 201, r.content
    return r.json()["article"]


# --- JWT ---

def test_jwt_ida_y_vuelta_y_vencimiento():
    token = jwt.emitir(7, ahora=1_000)
    assert jwt.verificar(token, ahora=1_001) == 7
    with pytest.raises(jwt.TokenInvalido):
        jwt.verificar(token, ahora=1_000 + jwt.VIGENCIA_S)


def _forjar(cabecera, cuerpo, firma=None):
    def b64(o):
        return jwt._b64(json.dumps(o).encode())
    base = f"{b64(cabecera)}.{b64(cuerpo)}"
    return f"{base}.{firma if firma is not None else jwt._firmar(base)}"


@pytest.mark.parametrize("token", [
    "", "a.b", "a.b.c.d", "no.es.jwt",
    _forjar({"alg": "none", "typ": "JWT"}, {"sub": 1, "exp": 9e12}, ""),            # alg none
    _forjar({"alg": "HS512", "typ": "JWT"}, {"sub": 1, "exp": 9e12}),                # otro algoritmo, bien firmado
    _forjar({"alg": "HS256"}, {"sub": 1}),                                           # sin vencimiento
    _forjar({"alg": "HS256"}, {"sub": "1", "exp": 9e12}),                            # sub no entero
    _forjar({"alg": "HS256"}, {"sub": True, "exp": 9e12}),                           # bool no es entero
    _forjar({"alg": "HS256"}, {"sub": 1, "exp": 9e12}, firma="firma-falsa"),
])
def test_jwt_rechaza_tokens_malos(token):
    with pytest.raises(jwt.TokenInvalido):
        jwt.verificar(token)


def test_jwt_con_cuerpo_alterado_no_pasa():
    cabecera, _, firma = jwt.emitir(1).split(".")
    cuerpo = jwt._json({"sub": 2, "iat": 0, "exp": int(time.time()) + 999})
    with pytest.raises(jwt.TokenInvalido):
        jwt.verificar(f"{cabecera}.{cuerpo}.{firma}")


# --- cuentas ---

def test_registro_ingreso_y_usuario_actual():
    registrar("ana")
    r = pedir("post", "/api/conduit/users/login", {"email": "ANA@ejemplo.com", "password": CLAVE})
    assert r.status_code == 200 and "password" not in r.content.decode()
    yo = pedir("get", "/api/conduit/user", token=r.json()["user"]["token"]).json()["user"]
    assert yo["username"] == "ana" and yo["email"] == "ana@ejemplo.com"


@pytest.mark.parametrize("datos", [
    {"username": "ab", "email": "a@b.com", "password": CLAVE},
    {"username": "con espacio", "email": "a@b.com", "password": CLAVE},
    {"username": "ana", "email": "no-es-email", "password": CLAVE},
    {"username": "ana", "email": "a@b.com", "password": "123"},
    {"username": "ana", "email": "a@b.com"},
])
def test_registro_valida(datos):
    assert pedir("post", "/api/conduit/users", datos).status_code == 400


def test_registro_rechaza_duplicados_sin_importar_mayusculas():
    registrar("ana")
    for datos in ({"username": "ana", "email": "otra@ejemplo.com"}, {"username": "otra", "email": "ANA@ejemplo.com"}):
        assert pedir("post", "/api/conduit/users", {**datos, "password": CLAVE}).status_code == 409


def test_ingreso_incorrecto_no_distingue_la_causa():
    registrar("ana")
    entrada = "/api/conduit/users/login"
    mala_clave = pedir("post", entrada, {"email": "ana@ejemplo.com", "password": "otra-clave-123"})
    sin_cuenta = pedir("post", entrada, {"email": "nadie@ejemplo.com", "password": CLAVE})
    assert mala_clave.status_code == sin_cuenta.status_code == 401
    assert mala_clave.content == sin_cuenta.content


def test_autenticacion_exigida_y_token_malo():
    assert pedir("get", "/api/conduit/user").status_code == 401
    assert pedir("get", "/api/conduit/user", token="basura").status_code == 401
    assert pedir("get", "/api/conduit/articles", token="basura").status_code == 401
    assert pedir("get", "/api/conduit/articles").status_code == 200   # lectura pública sin token
    assert Client().get("/api/conduit/user", HTTP_AUTHORIZATION="Bearer x").status_code == 401


def test_token_de_usuario_inactivo_o_borrado(django_user_model):
    token = registrar("ana")
    django_user_model.objects.filter(username="ana").update(is_active=False)
    assert pedir("get", "/api/conduit/user", token=token).status_code == 401


def test_actualizar_usuario():
    token = registrar("ana")
    registrar("beto")
    cambios = {"bio": "Hola", "email": "nuevo@ejemplo.com", "password": "otra-clave-456"}
    r = pedir("put", "/api/conduit/user", cambios, token)
    assert r.status_code == 200 and r.json()["user"]["bio"] == "Hola"
    entrada = {"email": "nuevo@ejemplo.com", "password": "otra-clave-456"}
    assert pedir("post", "/api/conduit/users/login", entrada).status_code == 200
    assert pedir("put", "/api/conduit/user", {"email": "beto@ejemplo.com"}, token).status_code == 409
    assert pedir("put", "/api/conduit/user", {"bio": "x" * 301}, token).status_code == 400


# --- artículos ---

def test_crear_leer_editar_borrar_articulo():
    token = registrar("ana")
    nota = publicar(token)
    assert nota["slug"].startswith("mi-primer-articulo-") and nota["tags"] == ["django", "sql"]
    assert nota["author"]["username"] == "ana" and nota["favoritesCount"] == 0
    ruta = f"/api/conduit/articles/{nota['slug']}"
    assert pedir("get", ruta).json()["article"]["title"] == "Mi primer artículo"
    cambios = {"article": {"title": "Nuevo título", "tags": ["python"]}}
    editado = pedir("put", ruta, cambios, token).json()["article"]
    assert editado["title"] == "Nuevo título" and editado["tags"] == ["python"] and editado["slug"] == nota["slug"]
    assert pedir("delete", ruta, token=token).status_code == 204
    assert pedir("get", ruta).status_code == 404


def test_solo_el_autor_edita_o_borra():
    nota = publicar(registrar("ana"))
    otro = registrar("beto")
    ruta = f"/api/conduit/articles/{nota['slug']}"
    assert pedir("put", ruta, {"article": {"title": "Hackeado"}}, otro).status_code == 403
    assert pedir("delete", ruta, token=otro).status_code == 403
    assert pedir("delete", ruta).status_code == 401
    assert Articulo.objects.get().titulo == "Mi primer artículo"


@pytest.mark.parametrize("articulo", [
    {}, {"title": "", "description": "d", "body": "c"}, {"title": "t", "description": "d"},
    {"title": "t", "description": "d", "body": "c", "tags": "django"},
    {"title": "t", "description": "d", "body": "c", "tags": [1]},
    {"title": "t", "description": "d", "body": "c", "tags": [f"e{n}" for n in range(11)]},
])
def test_articulo_invalido(articulo):
    assert pedir("post", "/api/conduit/articles", {"article": articulo}, registrar("ana")).status_code == 400
    assert not Articulo.objects.exists()


def test_titulos_iguales_tienen_slugs_distintos():
    token = registrar("ana")
    assert publicar(token, "Igual")["slug"] != publicar(token, "Igual")["slug"]


def test_filtros_y_paginacion():
    ana, beto = registrar("ana"), registrar("beto")
    primero = publicar(ana, "Uno", ["django"])
    publicar(ana, "Dos", ["python"])
    publicar(beto, "Tres", ["django"])
    pedir("post", f"/api/conduit/articles/{primero['slug']}/favorite", token=beto)
    def titulos(consulta):
        datos = pedir("get", f"/api/conduit/articles?{consulta}").json()
        return [a["title"] for a in datos["articles"]], datos["articlesCount"]
    assert titulos("") == (["Tres", "Dos", "Uno"], 3)
    assert titulos("tag=django") == (["Tres", "Uno"], 2)
    assert titulos("author=ana") == (["Dos", "Uno"], 2)
    assert titulos("favorited=beto") == (["Uno"], 1)
    assert titulos("limit=1&offset=1") == (["Dos"], 3)
    datos = pedir("get", "/api/conduit/articles?favorited=beto").json()["articles"][0]
    assert datos["favoritesCount"] == 1          # el filtro no falsea el conteo
    for malo in ("limit=-1", "limit=abc", "limit=101", "offset=x"):
        assert pedir("get", f"/api/conduit/articles?{malo}").status_code == 400


def test_consultas_constantes_al_listar(django_assert_max_num_queries):
    ana, beto = registrar("ana"), registrar("beto")
    for n in range(8):
        publicar(ana if n % 2 else beto, f"Artículo {n}", ["a", "b", f"t{n}"])
    with django_assert_max_num_queries(5):
        assert len(pedir("get", "/api/conduit/articles?limit=50", token=ana).json()["articles"]) == 8


# --- favoritos, seguimientos, feed ---

def test_favoritos_son_idempotentes_y_se_cuentan():
    ana, beto = registrar("ana"), registrar("beto")
    ruta = f"/api/conduit/articles/{publicar(ana)['slug']}/favorite"
    assert pedir("post", ruta).status_code == 401
    for _ in range(2):
        assert pedir("post", ruta, token=beto).json()["article"]["favoritesCount"] == 1
    pedir("post", ruta, token=ana)
    datos = pedir("get", ruta.removesuffix("/favorite"), token=beto).json()["article"]
    assert datos["favorited"] is True and datos["favoritesCount"] == 2
    assert pedir("get", ruta.removesuffix("/favorite")).json()["article"]["favorited"] is False
    assert pedir("delete", ruta, token=beto).json()["article"]["favoritesCount"] == 1


def test_seguir_y_feed():
    ana, beto, carla = registrar("ana"), registrar("beto"), registrar("carla")
    publicar(ana, "De Ana")
    publicar(carla, "De Carla")
    assert pedir("get", "/api/conduit/articles/feed", token=beto).json()["articles"] == []
    r = pedir("post", "/api/conduit/profiles/ana/follow", token=beto)
    assert r.json()["profile"] == {"username": "ana", "bio": "", "following": True}
    pedir("post", "/api/conduit/profiles/ana/follow", token=beto)
    assert Seguimiento.objects.count() == 1
    feed = pedir("get", "/api/conduit/articles/feed", token=beto).json()
    assert [a["title"] for a in feed["articles"]] == ["De Ana"] and feed["articles"][0]["author"]["following"] is True
    assert pedir("get", "/api/conduit/profiles/ana", token=beto).json()["profile"]["following"] is True
    assert pedir("get", "/api/conduit/profiles/ana").json()["profile"]["following"] is False
    assert pedir("delete", "/api/conduit/profiles/ana/follow", token=beto).json()["profile"]["following"] is False
    assert pedir("get", "/api/conduit/articles/feed").status_code == 401


def test_no_se_puede_seguir_a_uno_mismo_ni_a_inexistentes():
    ana = registrar("ana")
    assert pedir("post", "/api/conduit/profiles/ana/follow", token=ana).status_code == 400
    assert pedir("post", "/api/conduit/profiles/fantasma/follow", token=ana).status_code == 404
    assert pedir("get", "/api/conduit/profiles/fantasma").status_code == 404


# --- comentarios y etiquetas ---

def test_comentarios_y_permisos():
    ana, beto, carla = registrar("ana"), registrar("beto"), registrar("carla")
    slug = publicar(ana)["slug"]
    ruta = f"/api/conduit/articles/{slug}/comments"
    assert pedir("post", ruta, {"comment": {"body": "Hola"}}).status_code == 401
    assert pedir("post", ruta, {"comment": {"body": ""}}, beto).status_code == 400
    de_beto = pedir("post", ruta, {"comment": {"body": "De Beto"}}, beto).json()["comment"]
    de_carla = pedir("post", ruta, {"comment": {"body": "De Carla"}}, carla).json()["comment"]
    assert [c["body"] for c in pedir("get", ruta).json()["comments"]] == ["De Carla", "De Beto"]
    assert pedir("delete", f"{ruta}/{de_beto['id']}", token=carla).status_code == 403   # ni autor ni dueño
    assert pedir("delete", f"{ruta}/{de_beto['id']}", token=beto).status_code == 204    # el autor
    assert pedir("delete", f"{ruta}/{de_carla['id']}", token=ana).status_code == 204    # el dueño del artículo
    assert not Comentario.objects.exists()


def test_comentario_de_otro_articulo_no_se_borra_por_la_ruta_equivocada():
    ana = registrar("ana")
    uno, dos = publicar(ana, "Uno")["slug"], publicar(ana, "Dos")["slug"]
    c = pedir("post", f"/api/conduit/articles/{uno}/comments", {"comment": {"body": "x"}}, ana).json()["comment"]
    assert pedir("delete", f"/api/conduit/articles/{dos}/comments/{c['id']}", token=ana).status_code == 404


def test_etiquetas_solo_las_usadas():
    ana = registrar("ana")
    nota = publicar(ana, etiquetas=["zeta", "alfa"])
    assert pedir("get", "/api/conduit/tags").json() == {"tags": ["alfa", "zeta"]}
    pedir("delete", f"/api/conduit/articles/{nota['slug']}", token=ana)
    assert pedir("get", "/api/conduit/tags").json() == {"tags": []}


def test_metodos_no_permitidos_y_json_invalido():
    assert pedir("delete", "/api/conduit/tags").status_code == 405
    r = Client().post("/api/conduit/users", "{no es json", content_type="application/json")
    assert r.status_code == 400
