import re
import secrets

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import BooleanField, Count, Exists, OuterRef, Value
from django.utils.text import slugify

from config.api import Conflicto, texto

from .models import Articulo, Etiqueta, Favorito, Perfil, Seguimiento

Usuario = get_user_model()
NOMBRE_USUARIO = re.compile(r"[A-Za-z0-9_]{3,30}")
MAX_ETIQUETAS = 10


def _email(datos: dict) -> str:
    email = texto(datos, "email", 254).lower()
    validate_email(email)
    return email


def registrar(datos: dict):
    nombre, email, clave = texto(datos, "username", 30), _email(datos), datos.get("password")
    if not NOMBRE_USUARIO.fullmatch(nombre):
        raise ValidationError("'username' admite letras, números y guion bajo (3 a 30).")
    if not isinstance(clave, str):
        raise ValidationError("'password' es obligatorio.")
    validate_password(clave)
    try:
        with transaction.atomic():
            usuario = Usuario.objects.create_user(nombre, password=clave)
            Perfil.objects.create(usuario=usuario, email=email)
    except IntegrityError as exc:
        raise Conflicto("Ese usuario o ese email ya existen.") from exc
    return usuario


_CLAVE_FALSA = None


def autenticar(datos: dict):
    """Mismo tiempo de respuesta exista o no el email, para no revelar quién tiene cuenta."""
    global _CLAVE_FALSA
    perfil = Perfil.objects.select_related("usuario").filter(email__iexact=_email(datos)).first()
    clave = datos.get("password")
    if not isinstance(clave, str):
        raise ValidationError("'password' es obligatorio.")
    if perfil is None:
        from django.contrib.auth.hashers import check_password, make_password
        _CLAVE_FALSA = _CLAVE_FALSA or make_password("clave-falsa")
        check_password(clave, _CLAVE_FALSA)
        return None
    usuario = perfil.usuario
    return usuario if usuario.check_password(clave) and usuario.is_active else None


def actualizar_usuario(usuario, datos: dict) -> None:
    with transaction.atomic():
        if "email" in datos:
            usuario.perfil.email = _email(datos)
        if "bio" in datos:
            if not isinstance(datos["bio"], str) or len(datos["bio"]) > 300:
                raise ValidationError("'bio' admite hasta 300 caracteres.")
            usuario.perfil.bio = datos["bio"].strip()
        if "password" in datos:
            if not isinstance(datos["password"], str):
                raise ValidationError("'password' tiene que ser texto.")
            validate_password(datos["password"], usuario)
            usuario.set_password(datos["password"])
            usuario.save(update_fields=["password"])
        try:
            usuario.perfil.save()
        except IntegrityError as exc:
            raise Conflicto("Ese email ya está en uso.") from exc


def articulos(usuario):
    """Artículos con todo lo que se muestra, en un número fijo de consultas."""
    falso = Value(False, output_field=BooleanField())
    consulta = (Articulo.objects.select_related("autor__perfil").prefetch_related("etiquetas")
                .annotate(n_favoritos=Count("favoritos", distinct=True))
                .order_by("-creado", "-id"))  # con agregados Django ignora el orden del modelo
    if usuario is None:
        return consulta.annotate(favorito=falso, sigue=falso)
    return consulta.annotate(
        favorito=Exists(Favorito.objects.filter(usuario=usuario, articulo=OuterRef("pk"))),
        sigue=Exists(Seguimiento.objects.filter(seguidor=usuario, seguido=OuterRef("autor_id"))),
    )


def _etiquetas(datos: dict) -> list[str]:
    bruto = datos.get("tags", [])
    if not isinstance(bruto, list) or len(bruto) > MAX_ETIQUETAS:
        raise ValidationError(f"'tags' es una lista de hasta {MAX_ETIQUETAS} elementos.")
    nombres = []
    for nombre in bruto:
        if not isinstance(nombre, str) or not 1 <= len(nombre.strip()) <= 30:
            raise ValidationError("Cada etiqueta tiene hasta 30 caracteres.")
        nombres.append(nombre.strip().lower())
    return sorted(set(nombres))


def _asignar_etiquetas(articulo: Articulo, nombres: list[str]) -> None:
    existentes = {e.nombre: e for e in Etiqueta.objects.filter(nombre__in=nombres)}
    for nombre in nombres:
        if nombre not in existentes:
            existentes[nombre], _ = Etiqueta.objects.get_or_create(nombre=nombre)
    articulo.etiquetas.set(existentes.values())


def crear_articulo(autor, datos: dict) -> Articulo:
    titulo = texto(datos, "title", 120)
    campos = {"descripcion": texto(datos, "description", 300), "cuerpo": texto(datos, "body", 20_000)}
    nombres = _etiquetas(datos)
    base = slugify(titulo)[:100] or "articulo"
    with transaction.atomic():
        articulo = Articulo.objects.create(autor=autor, titulo=titulo, slug=f"{base}-{secrets.token_hex(3)}", **campos)
        _asignar_etiquetas(articulo, nombres)
    return articulo


def editar_articulo(articulo: Articulo, datos: dict) -> None:
    campos = (("title", "titulo", 120), ("description", "descripcion", 300), ("body", "cuerpo", 20_000))
    for clave, campo, maximo in campos:
        if clave in datos:
            setattr(articulo, campo, texto(datos, clave, maximo))
    nombres = _etiquetas(datos) if "tags" in datos else None
    with transaction.atomic():
        articulo.save()
        if nombres is not None:
            _asignar_etiquetas(articulo, nombres)


def marcar_favorito(usuario, articulo: Articulo, activo: bool) -> None:
    if activo:
        Favorito.objects.get_or_create(usuario=usuario, articulo=articulo)
    else:
        Favorito.objects.filter(usuario=usuario, articulo=articulo).delete()


def seguir(seguidor, seguido, activo: bool) -> None:
    if activo:
        if seguidor.pk == seguido.pk:
            raise ValidationError("No podés seguirte a vos mismo.")
        Seguimiento.objects.get_or_create(seguidor=seguidor, seguido=seguido)
    else:
        Seguimiento.objects.filter(seguidor=seguidor, seguido=seguido).delete()
