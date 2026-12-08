from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404

from config.api import leer_json, texto

from . import serializadores as ser
from . import servicios
from .http import Prohibido, endpoint, requerido
from .models import Comentario, Etiqueta, Favorito, Seguimiento

Usuario = get_user_model()
LIMITE_MAXIMO = 100


def _numero(request, nombre: str, defecto: int, maximo: int) -> int:
    crudo = request.GET.get(nombre, str(defecto))
    if not crudo.isdecimal() or int(crudo) > maximo:
        raise ValidationError(f"'{nombre}' tiene que ser un entero entre 0 y {maximo}.")
    return int(crudo)


def _pagina(request, consulta, usuario) -> JsonResponse:
    limite, desde = _numero(request, "limit", 20, LIMITE_MAXIMO), _numero(request, "offset", 0, 1_000_000)
    total = consulta.count()
    filas = consulta[desde:desde + limite]
    return JsonResponse({"articles": [ser.articulo(a) for a in filas], "articlesCount": total})


def _articulo(request, slug):
    return get_object_or_404(servicios.articulos(request.usuario), slug=slug)


def _usuario_por_nombre(nombre):
    return get_object_or_404(Usuario.objects.select_related("perfil"), username=nombre)


@endpoint("POST")
def registro(request):
    usuario = servicios.registrar(leer_json(request))
    return JsonResponse({"user": ser.yo(usuario)}, status=201)


@endpoint("POST")
def ingreso(request):
    usuario = servicios.autenticar(leer_json(request))
    if usuario is None:
        return JsonResponse({"error": "Email o contraseña incorrectos."}, status=401)
    return JsonResponse({"user": ser.yo(usuario)})


@endpoint("GET", "PUT")
def usuario_actual(request):
    usuario = requerido(request)
    if request.method == "PUT":
        servicios.actualizar_usuario(usuario, leer_json(request))
    return JsonResponse({"user": ser.yo(usuario)})


def _sigue(request, otro) -> bool:
    return bool(request.usuario) and Seguimiento.objects.filter(seguidor=request.usuario, seguido=otro).exists()


@endpoint("GET")
def perfil(request, nombre):
    otro = _usuario_por_nombre(nombre)
    return JsonResponse({"profile": ser.perfil(otro, _sigue(request, otro))})


@endpoint("POST", "DELETE")
def seguir(request, nombre):
    usuario, otro = requerido(request), _usuario_por_nombre(nombre)
    servicios.seguir(usuario, otro, request.method == "POST")
    return JsonResponse({"profile": ser.perfil(otro, request.method == "POST")})


@endpoint("GET", "POST")
def articulos(request):
    if request.method == "POST":
        autor = requerido(request)
        nuevo = servicios.crear_articulo(autor, leer_json(request).get("article") or {})
        return JsonResponse({"article": ser.articulo(servicios.articulos(autor).get(pk=nuevo.pk))}, status=201)
    consulta = servicios.articulos(request.usuario)
    if etiqueta := request.GET.get("tag"):
        consulta = consulta.filter(etiquetas__nombre=etiqueta.lower())
    if autor := request.GET.get("author"):
        consulta = consulta.filter(autor__username=autor)
    if favorito_de := request.GET.get("favorited"):
        consulta = consulta.filter(pk__in=Favorito.objects.filter(usuario__username=favorito_de).values("articulo"))
    return _pagina(request, consulta, request.usuario)


@endpoint("GET")
def feed(request):
    usuario = requerido(request)
    siguiendo = Seguimiento.objects.filter(seguidor=usuario).values("seguido")
    return _pagina(request, servicios.articulos(usuario).filter(autor__in=siguiendo), usuario)


@endpoint("GET", "PUT", "DELETE")
def articulo(request, slug):
    nota = _articulo(request, slug)
    if request.method != "GET":
        if requerido(request).pk != nota.autor_id:
            raise Prohibido
        if request.method == "DELETE":
            nota.delete()
            return HttpResponse(status=204)
        servicios.editar_articulo(nota, leer_json(request).get("article") or {})
        nota = _articulo(request, slug)
    return JsonResponse({"article": ser.articulo(nota)})


@endpoint("POST", "DELETE")
def favorito(request, slug):
    usuario = requerido(request)
    nota = get_object_or_404(servicios.articulos(usuario), slug=slug)
    servicios.marcar_favorito(usuario, nota, request.method == "POST")
    return JsonResponse({"article": ser.articulo(_articulo(request, slug))})


@endpoint("GET", "POST")
def comentarios(request, slug):
    nota = _articulo(request, slug)
    if request.method == "POST":
        autor = requerido(request)
        datos = leer_json(request).get("comment") or {}
        nuevo = Comentario.objects.create(articulo=nota, autor=autor, cuerpo=texto(datos, "body", 2_000))
        return JsonResponse({"comment": ser.comentario(nuevo, False)}, status=201)
    filas = list(nota.comentarios.select_related("autor__perfil"))
    seguidos = set()
    if request.usuario:
        seguidos = set(Seguimiento.objects.filter(seguidor=request.usuario, seguido__in=[c.autor_id for c in filas])
                       .values_list("seguido_id", flat=True))
    return JsonResponse({"comments": [ser.comentario(c, c.autor_id in seguidos) for c in filas]})


@endpoint("DELETE")
def comentario(request, slug, comentario_id):
    usuario = requerido(request)
    fila = get_object_or_404(Comentario.objects.select_related("articulo"), pk=comentario_id, articulo__slug=slug)
    if usuario.pk not in (fila.autor_id, fila.articulo.autor_id):
        raise Prohibido
    fila.delete()
    return HttpResponse(status=204)


@endpoint("GET")
def etiquetas(request):
    return JsonResponse({"tags": list(Etiqueta.objects.filter(articulos__isnull=False).distinct()
                                      .order_by("nombre").values_list("nombre", flat=True))})


