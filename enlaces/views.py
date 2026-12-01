import secrets
from datetime import timedelta
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator, validate_slug
from django.db import IntegrityError, transaction
from django.db.models import F, Sum
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_safe

from config.api import Conflicto, api, entero, leer_json, texto

from .models import Enlace, VisitasDiarias

# Sin caracteres que se confunden al dictarlos (0/o, 1/l/i).
ALFABETO = "23456789abcdefghjkmnpqrstuvwxyz"


def validar_destino(url: str, host_propio: str) -> str:
    URLValidator(schemes=["http", "https"])(url)
    partes = urlsplit(url)
    if partes.username or partes.password:
        raise ValidationError("La dirección no puede incluir usuario ni contraseña.")
    if partes.netloc.lower() == host_propio.lower():
        raise ValidationError("No se pueden acortar enlaces de este mismo sitio: generaría bucles.")
    return url


@api("POST")
def crear(request):
    datos = leer_json(request)
    destino = validar_destino(texto(datos, "destino", 2000), request.get_host())
    vence = timezone.now() + timedelta(days=entero(datos, "dias", 1, 3650)) if "dias" in datos else None
    propio = datos.get("codigo")
    if propio is not None:
        propio = texto(datos, "codigo", 32).lower()
        validate_slug(propio)
    for _ in range(5):
        codigo = propio or "".join(secrets.choice(ALFABETO) for _ in range(6))
        try:
            with transaction.atomic():
                Enlace.objects.create(codigo=codigo, destino=destino, vence=vence)
        except IntegrityError:
            if propio:
                raise Conflicto("Ese código ya está en uso.") from None
            continue
        return JsonResponse({"codigo": codigo, "url": request.build_absolute_uri(f"/e/{codigo}")}, status=201)
    raise Conflicto("No se pudo generar un código. Probá de nuevo.")


@api("GET")
def estadisticas(request, codigo):
    if not request.user.is_staff:
        return JsonResponse({"error": "No tenés permiso."}, status=403)
    enlace = get_object_or_404(Enlace, codigo=codigo)
    return JsonResponse({
        "destino": enlace.destino,
        "total": enlace.dias.aggregate(t=Sum("cantidad"))["t"] or 0,
        "por_dia": [{"dia": d.dia.isoformat(), "visitas": d.cantidad} for d in enlace.dias.order_by("dia")],
    })


@require_safe
def redirigir(request, codigo):
    enlace = get_object_or_404(Enlace, codigo=codigo.lower())
    if enlace.vence and enlace.vence <= timezone.now():
        return HttpResponse("Este enlace venció.", status=410, content_type="text/plain; charset=utf-8")
    if request.method == "GET":
        dia, _ = VisitasDiarias.objects.get_or_create(enlace=enlace, dia=timezone.localdate())
        # F() suma dentro de la base: no se pierden visitas simultáneas.
        VisitasDiarias.objects.filter(pk=dia.pk).update(cantidad=F("cantidad") + 1)
    respuesta = HttpResponseRedirect(enlace.destino)
    respuesta["Cache-Control"] = "no-store"
    return respuesta
