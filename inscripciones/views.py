from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404

from config.api import api, leer_json, texto

from . import servicios
from .models import Curso


@api("GET")
def cursos(request):
    lista = Curso.objects.annotate(
        confirmadas=Count("inscripciones", filter=Q(inscripciones__estado="confirmada")),
        espera=Count("inscripciones", filter=Q(inscripciones__estado="espera")),
    ).order_by("nombre", "id")
    return JsonResponse({"cursos": [
        {"id": c.id, "nombre": c.nombre, "cupo": c.cupo, "en_espera": c.espera,
         "libres": max(0, c.cupo - c.confirmadas)}
        for c in lista
    ]})


@api("POST")
def inscribir(request, curso_id):
    get_object_or_404(Curso, pk=curso_id)
    i = servicios.inscribir(curso_id, texto(leer_json(request), "email", 254))
    return JsonResponse({"email": i.email, "estado": i.estado}, status=201)


@api("POST")
def baja(request, curso_id):
    get_object_or_404(Curso, pk=curso_id)
    sube = servicios.dar_de_baja(curso_id, texto(leer_json(request), "email", 254))
    return JsonResponse({"promovida": sube.email if sube else None})
