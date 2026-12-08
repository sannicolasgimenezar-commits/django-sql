from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_safe

from config.api import api, entero, leer_json, texto

from . import servicios
from .models import Sitio

ETIQUETAS = {"operativo": "Operativo", "con_fallas": "Con fallas", "caido": "Caído", "sin_datos": "Sin datos todavía"}


@require_safe
def pagina(request):
    ahora = timezone.now()
    sitios = [{**s, "etiqueta": ETIQUETAS[s["estado"]]} for s in servicios.estado_general(ahora)]
    todo_bien = all(s["estado"] == "operativo" for s in sitios)
    return render(request, "monitoreo/estado.html", {
        "sitios": sitios, "todo_bien": todo_bien, "hay_sitios": bool(sitios),
        "incidentes": servicios.incidentes_recientes(ahora), "ahora": ahora,
    })


@api("GET", escribe_con_permiso=False)
def estado(request):
    ahora = timezone.now()
    return JsonResponse({
        "generado": ahora.isoformat(),
        "sitios": servicios.estado_general(ahora),
        "incidentes": [{"sitio": i.sitio.nombre, "desde": i.desde.isoformat(), "hasta": i.hasta and i.hasta.isoformat(),
                        "motivo": i.motivo} for i in servicios.incidentes_recientes(ahora)],
    })


@api("POST")
def crear_sitio(request):
    datos = leer_json(request)
    url = texto(datos, "url", 500)
    servicios.validar_url(url)
    sitio = Sitio(nombre=texto(datos, "nombre", 80), url=url, intervalo=entero(datos, "intervalo", 30, 86_400))
    try:
        sitio.full_clean()
    except ValidationError as exc:
        raise ValidationError(exc.messages) from exc
    sitio.save()
    return JsonResponse({"id": sitio.id}, status=201)
