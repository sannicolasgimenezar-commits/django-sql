"""Utilidades compartidas por las API JSON."""

import json
from functools import wraps

from django.core.exceptions import ValidationError
from django.http import Http404, JsonResponse


class Conflicto(Exception):
    """La operación es válida pero choca con el estado actual."""


def error(mensaje: str, estado: int) -> JsonResponse:
    return JsonResponse({"error": mensaje}, status=estado)


def leer_json(request) -> dict:
    try:
        datos = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValidationError("El cuerpo no es JSON válido.") from exc
    if not isinstance(datos, dict):
        raise ValidationError("Se esperaba un objeto JSON.")
    return datos


def entero(datos: dict, campo: str, minimo: int = 1, maximo: int = 1_000_000) -> int:
    valor = datos.get(campo)
    # bool es subclase de int en Python: hay que excluirlo.
    if not isinstance(valor, int) or isinstance(valor, bool) or not minimo <= valor <= maximo:
        raise ValidationError(f"'{campo}' tiene que ser un entero entre {minimo} y {maximo}.")
    return valor


def texto(datos: dict, campo: str, maximo: int = 200) -> str:
    valor = datos.get(campo)
    if not isinstance(valor, str) or not valor.strip() or len(valor.strip()) > maximo:
        raise ValidationError(f"'{campo}' es obligatorio (hasta {maximo} caracteres).")
    return valor.strip()


def api(*metodos: str, escribe_con_permiso: bool = True):
    """Limita métodos, exige personal autenticado para escribir y traduce errores a JSON.

    La protección CSRF de Django sigue activa.
    """
    def decorar(vista):
        @wraps(vista)
        def envuelta(request, *args, **kwargs):
            if request.method not in metodos:
                respuesta = error("Método no permitido.", 405)
                respuesta["Allow"] = ", ".join(metodos)
                return respuesta
            if escribe_con_permiso and request.method not in ("GET", "HEAD"):
                if not request.user.is_authenticated:
                    return error("Iniciá sesión para hacer cambios.", 401)
                if not request.user.is_staff:
                    return error("No tenés permiso.", 403)
            try:
                return vista(request, *args, **kwargs)
            except ValidationError as exc:
                return error(" ".join(exc.messages), 400)
            except Conflicto as exc:
                return error(str(exc), 409)
            except Http404:
                return error("No encontrado.", 404)
        return envuelta
    return decorar
