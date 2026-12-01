from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone

from config.api import api, leer_json, texto

from . import servicios
from .models import Libro, Prestamo


def _prestamo(p: Prestamo) -> dict:
    hoy = timezone.localdate()
    return {"id": p.id, "ejemplar": p.ejemplar.codigo, "libro": p.ejemplar.libro.titulo, "socio": p.socio,
            "vence": p.vence.isoformat(), "devuelto": p.devuelto and p.devuelto.isoformat(),
            "multa": str(servicios.multa(p, hoy))}


@api("GET", "POST")
def libros(request):
    if request.method == "POST":
        datos = leer_json(request)
        isbn = texto(datos, "isbn", 13)
        if not (isbn.isdigit() and len(isbn) == 13):
            raise ValidationError("El ISBN tiene 13 dígitos.")
        libro = Libro(titulo=texto(datos, "titulo"), autor=texto(datos, "autor", 120), isbn=isbn)
        libro.full_clean()
        libro.save()
        return JsonResponse({"id": libro.id}, status=201)
    consulta = Libro.objects.annotate(
        total=Count("ejemplares", distinct=True),
        prestados=Count("ejemplares__prestamos", filter=Q(ejemplares__prestamos__devuelto__isnull=True)),
    ).order_by("titulo", "id")
    if q := request.GET.get("q", "").strip():
        consulta = consulta.filter(Q(titulo__icontains=q) | Q(autor__icontains=q))
    pagina = Paginator(consulta, 20).get_page(request.GET.get("pagina"))
    return JsonResponse({
        "total": pagina.paginator.count,
        "paginas": pagina.paginator.num_pages,
        "libros": [{"id": b.id, "titulo": b.titulo, "autor": b.autor, "isbn": b.isbn,
                    "disponibles": b.total - b.prestados} for b in pagina],
    })


@api("POST")
def prestar(request, libro_id):
    libro = get_object_or_404(Libro, pk=libro_id)
    prestamo = servicios.prestar(libro, texto(leer_json(request), "socio", 120), timezone.localdate())
    return JsonResponse(_prestamo(prestamo), status=201)


@api("POST")
def devolver(request, prestamo_id):
    return JsonResponse(_prestamo(servicios.devolver(prestamo_id, timezone.localdate())))


@api("GET")
def vencidos(request):
    # Los nombres de socios son datos personales: solo los ve el personal.
    if not request.user.is_staff:
        return JsonResponse({"error": "No tenés permiso."}, status=403)
    lista = Prestamo.objects.filter(devuelto__isnull=True, vence__lt=timezone.localdate()).select_related(
        "ejemplar__libro").order_by("vence")
    return JsonResponse({"prestamos": [_prestamo(p) for p in lista]})
