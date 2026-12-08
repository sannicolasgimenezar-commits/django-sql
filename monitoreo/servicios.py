"""Comprobación de sitios, incidentes y disponibilidad.

Un monitor pide direcciones que alguien escribió: si no se controla, sirve para espiar la red interna
(SSRF). Por eso `validar_url` rechaza direcciones privadas, locales y de metadatos de la nube, y
`medir` no sigue redirecciones, que podrían llevar a una de ellas.
"""

import ipaddress
import socket
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Avg, Count, Exists, OuterRef, Q, Subquery

from .models import Chequeo, Incidente, Sitio

FALLOS_PARA_INCIDENTE = 2
HILOS = 8


@dataclass(frozen=True)
class Resultado:
    ok: bool
    estado_http: int | None
    ms: int | None
    error: str = ""


def validar_url(url: str) -> None:
    partes = urlsplit(url)
    if partes.scheme not in ("http", "https") or not partes.hostname:
        raise ValidationError("La dirección tiene que empezar con http:// o https://.")
    if partes.username or partes.password:
        raise ValidationError("La dirección no puede incluir usuario ni contraseña.")
    if settings.MONITOREO_PERMITIR_PRIVADAS:
        return
    try:
        destinos = socket.getaddrinfo(partes.hostname, partes.port or 443, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValidationError("No se pudo resolver el dominio.") from exc
    for destino in destinos:
        ip = ipaddress.ip_address(destino[4][0])
        ip = getattr(ip, "ipv4_mapped", None) or ip  # ::ffff:127.0.0.1 es 127.0.0.1
        if not ip.is_global:
            raise ValidationError("La dirección apunta a una red privada o local.")


class SinRedirecciones(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def medir(url: str, timeout: float = 10) -> Resultado:
    try:
        validar_url(url)
    except ValidationError as exc:
        return Resultado(False, None, None, " ".join(exc.messages))
    pedido = urllib.request.Request(url, headers={"User-Agent": "monitor-django/1.0"})
    inicio = time.monotonic()
    try:
        with urllib.request.build_opener(SinRedirecciones).open(pedido, timeout=timeout) as respuesta:
            estado = respuesta.status
    except urllib.error.HTTPError as exc:  # 3xx sin seguir, 4xx y 5xx llegan acá
        estado = exc.code
    except (urllib.error.URLError, OSError) as exc:  # incluye tiempo agotado y certificados inválidos
        return Resultado(False, None, None, str(getattr(exc, "reason", exc))[:200] or "Sin respuesta")
    ms = round((time.monotonic() - inicio) * 1000)
    ok = estado < 400
    return Resultado(ok, estado, ms, "" if ok else f"HTTP {estado}")


@transaction.atomic
def registrar(sitio: Sitio, resultado: Resultado, ahora) -> None:
    """Guarda el chequeo y abre o cierra el incidente según los últimos resultados."""
    Chequeo.objects.create(sitio=sitio, momento=ahora, ok=resultado.ok, estado_http=resultado.estado_http,
                           ms=resultado.ms, error=resultado.error)
    abierto = sitio.incidentes.filter(hasta__isnull=True).first()
    if resultado.ok:
        if abierto:
            abierto.hasta = ahora
            abierto.save(update_fields=["hasta"])
        return
    if abierto:
        return
    ultimos = list(sitio.chequeos.order_by("-momento", "-id").values_list("momento", "ok")[:FALLOS_PARA_INCIDENTE])
    if len(ultimos) == FALLOS_PARA_INCIDENTE and not any(ok for _, ok in ultimos):
        # Un solo fallo puede ser un tropiezo de red: se abre recién al repetirse.
        Incidente.objects.create(sitio=sitio, desde=ultimos[-1][0], motivo=resultado.error)


def ejecutar_ronda(ahora) -> int:
    """Comprueba los sitios que ya tocan. Devuelve cuántos comprobó."""
    ultimo = Chequeo.objects.filter(sitio=OuterRef("pk")).order_by("-momento", "-id").values("momento")[:1]
    pendientes = [s for s in Sitio.objects.filter(activo=True).annotate(ultimo=Subquery(ultimo))
                  if s.ultimo is None or s.ultimo + timedelta(seconds=s.intervalo) <= ahora]
    # Las esperas de red se hacen en paralelo; la base se escribe desde un solo hilo.
    with ThreadPoolExecutor(HILOS) as hilos:
        resultados = list(hilos.map(lambda s: medir(s.url), pendientes))
    for sitio, resultado in zip(pendientes, resultados, strict=True):
        registrar(sitio, resultado, ahora)
    return len(pendientes)


def estado_general(ahora) -> list[dict]:
    """Un renglón por sitio, en dos consultas sin importar cuántos sitios haya."""
    ultimo = Chequeo.objects.filter(sitio=OuterRef("pk")).order_by("-momento", "-id")
    dia, mes = ahora - timedelta(days=1), ahora - timedelta(days=30)
    sitios = Sitio.objects.filter(activo=True).annotate(
        ultimo_ok=Subquery(ultimo.values("ok")[:1]),
        caido=Exists(Incidente.objects.filter(sitio=OuterRef("pk"), hasta__isnull=True)),
        total_dia=Count("chequeos", filter=Q(chequeos__momento__gte=dia)),
        buenos_dia=Count("chequeos", filter=Q(chequeos__momento__gte=dia, chequeos__ok=True)),
        total_mes=Count("chequeos", filter=Q(chequeos__momento__gte=mes)),
        buenos_mes=Count("chequeos", filter=Q(chequeos__momento__gte=mes, chequeos__ok=True)),
        ms_medio=Avg("chequeos__ms", filter=Q(chequeos__momento__gte=dia, chequeos__ok=True)),
    ).order_by("nombre", "id")  # con agregados, Django ignora el orden del modelo

    def porcentaje(buenos, total):
        return round(100 * buenos / total, 2) if total else None

    def estado(s):
        if s.caido:
            return "caido"
        if s.ultimo_ok is None:
            return "sin_datos"
        return "operativo" if s.ultimo_ok else "con_fallas"

    return [{"nombre": s.nombre, "estado": estado(s), "disponibilidad_24h": porcentaje(s.buenos_dia, s.total_dia),
             "disponibilidad_30d": porcentaje(s.buenos_mes, s.total_mes),
             "ms_medio": round(s.ms_medio) if s.ms_medio is not None else None} for s in sitios]


def incidentes_recientes(ahora, dias: int = 30):
    return list(Incidente.objects.filter(desde__gte=ahora - timedelta(days=dias)).select_related("sitio")[:20])
