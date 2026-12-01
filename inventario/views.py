from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie

from config.api import Conflicto, api, entero, leer_json, texto

from .models import Articulo, Movimiento


def _con_stock():
    return Articulo.objects.annotate(stock=Coalesce(Sum("movimientos__cantidad"), 0)).order_by("nombre", "id")


def _articulo(a) -> dict:
    return {"id": a.id, "sku": a.sku, "nombre": a.nombre, "minimo": a.minimo, "stock": a.stock,
            "bajo": a.stock <= a.minimo}


@ensure_csrf_cookie
def pagina(request):
    indice = settings.BASE_DIR / "inventario" / "dist" / "index.html"
    if not indice.exists():
        return HttpResponse("Falta compilar la interfaz: cd inventario/web && npm ci && npm run build", status=503,
                            content_type="text/plain; charset=utf-8")
    return HttpResponse(indice.read_bytes())


@api("GET")
def sesion(request):
    u = request.user
    return JsonResponse({"usuario": u.get_username() if u.is_authenticated else None, "puede_editar": u.is_staff})


@api("GET", "POST")
def articulos(request):
    if request.method == "POST":
        datos = leer_json(request)
        a = Articulo(sku=texto(datos, "sku", 20).upper(), nombre=texto(datos, "nombre", 120),
                     minimo=entero(datos, "minimo", 0))
        a.full_clean()
        a.save()
        a.stock = 0
        return JsonResponse(_articulo(a), status=201)
    return JsonResponse({"articulos": [_articulo(a) for a in _con_stock()]})


@api("GET", "POST")
def movimientos(request, articulo_id):
    if request.method == "GET":
        if not request.user.is_staff:
            return JsonResponse({"error": "No tenés permiso."}, status=403)
        a = get_object_or_404(Articulo, pk=articulo_id)
        return JsonResponse({"movimientos": [
            {"id": m.id, "cantidad": m.cantidad, "nota": m.nota, "usuario": m.usuario.get_username(),
             "creado": m.creado.isoformat()}
            for m in a.movimientos.select_related("usuario")[:50]
        ]})
    datos = leer_json(request)
    cantidad = entero(datos, "cantidad", -100_000, 100_000)
    if cantidad == 0:
        raise ValidationError("La cantidad no puede ser cero.")
    nota = str(datos.get("nota", "")).strip()[:200]
    with transaction.atomic():
        # Se bloquea el artículo para que dos salidas simultáneas no dejen stock negativo.
        a = get_object_or_404(Articulo.objects.select_for_update(), pk=articulo_id)
        actual = a.movimientos.aggregate(s=Coalesce(Sum("cantidad"), 0))["s"]
        if actual + cantidad < 0:
            raise Conflicto(f"No alcanza el stock: quedan {actual}.")
        Movimiento.objects.create(articulo=a, cantidad=cantidad, nota=nota, usuario=request.user)
    return JsonResponse({"stock": actual + cantidad}, status=201)
