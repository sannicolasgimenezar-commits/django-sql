"""JWT HS256 hecho a mano con la biblioteca estándar.

Se verifica todo lo que importa: el algoritmo tiene que ser exactamente HS256 (no se acepta "none" ni
otro que elija quien manda el token), la firma se compara en tiempo constante y el vencimiento es
obligatorio. Los tokens no se pueden revocar antes de que venzan: por eso duran poco.
"""

import base64
import hashlib
import hmac
import json
import time

from django.conf import settings

VIGENCIA_S = 24 * 3600
_CABECERA = {"alg": "HS256", "typ": "JWT"}


class TokenInvalido(Exception):
    pass


def _b64(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode()


def _desb64(texto: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))
    except (ValueError, TypeError) as exc:
        raise TokenInvalido from exc


def _firmar(mensaje: str) -> str:
    return _b64(hmac.new(settings.SECRET_KEY.encode(), mensaje.encode(), hashlib.sha256).digest())


def _json(objeto: dict) -> str:
    return _b64(json.dumps(objeto, separators=(",", ":"), sort_keys=True).encode())


def emitir(usuario_id: int, ahora: float | None = None) -> str:
    ahora = int(time.time() if ahora is None else ahora)
    cuerpo = f"{_json(_CABECERA)}.{_json({'sub': usuario_id, 'iat': ahora, 'exp': ahora + VIGENCIA_S})}"
    return f"{cuerpo}.{_firmar(cuerpo)}"


def verificar(token: str, ahora: float | None = None) -> int:
    """Devuelve el id de usuario o lanza TokenInvalido."""
    partes = token.split(".")
    if len(partes) != 3:
        raise TokenInvalido
    cabecera_b64, cuerpo_b64, firma = partes
    if not hmac.compare_digest(firma.encode(), _firmar(f"{cabecera_b64}.{cuerpo_b64}").encode()):
        raise TokenInvalido
    try:
        cabecera, cuerpo = json.loads(_desb64(cabecera_b64)), json.loads(_desb64(cuerpo_b64))
    except ValueError as exc:
        raise TokenInvalido from exc
    if not isinstance(cabecera, dict) or cabecera.get("alg") != "HS256" or not isinstance(cuerpo, dict):
        raise TokenInvalido
    sub, exp = cuerpo.get("sub"), cuerpo.get("exp")
    ahora = time.time() if ahora is None else ahora
    if not isinstance(sub, int) or isinstance(sub, bool) or not isinstance(exp, int | float) or exp <= ahora:
        raise TokenInvalido
    return sub
