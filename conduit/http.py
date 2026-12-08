from functools import wraps

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.http import Http404
from django.views.decorators.csrf import csrf_exempt

from config.api import Conflicto, error

from . import jwt

ENCABEZADO = "Token "


class NoAutenticado(Exception):
    pass


class Prohibido(Exception):
    pass


def usuario_del_pedido(request):
    """Lee `Authorization: Token <jwt>`. Sin cabecera devuelve None; con un token malo, lanza NoAutenticado."""
    valor = request.headers.get("Authorization")
    if valor is None:
        return None
    if not valor.startswith(ENCABEZADO):
        raise NoAutenticado
    try:
        usuario_id = jwt.verificar(valor[len(ENCABEZADO):].strip())
    except jwt.TokenInvalido as exc:
        raise NoAutenticado from exc
    usuario = get_user_model().objects.select_related("perfil").filter(pk=usuario_id, is_active=True).first()
    if usuario is None:
        raise NoAutenticado
    return usuario


def requerido(request):
    if request.usuario is None:
        raise NoAutenticado
    return request.usuario


def endpoint(*metodos: str):
    """Limita métodos y traduce errores a JSON. La identidad viene solo del token, nunca de cookies,
    así que CSRF no aplica (un navegador no manda el token solo)."""
    def decorar(vista):
        @csrf_exempt
        @wraps(vista)
        def envuelta(request, *args, **kwargs):
            if request.method not in metodos:
                respuesta = error("Método no permitido.", 405)
                respuesta["Allow"] = ", ".join(metodos)
                return respuesta
            try:
                request.usuario = usuario_del_pedido(request)
                return vista(request, *args, **kwargs)
            except NoAutenticado:
                respuesta = error("Falta un token válido.", 401)
                respuesta["WWW-Authenticate"] = "Token"
                return respuesta
            except Prohibido:
                return error("No tenés permiso para esto.", 403)
            except ValidationError as exc:
                return error(" ".join(exc.messages), 400)
            except Conflicto as exc:
                return error(str(exc), 409)
            except Http404:
                return error("No encontrado.", 404)
        return envuelta
    return decorar
