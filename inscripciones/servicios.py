"""Inscripción con cupo y lista de espera.

Cada operación bloquea la fila del curso: en PostgreSQL, dos pedidos simultáneos por el
último lugar se atienden de a uno. SQLite ignora el bloqueo, pero admite un solo escritor.
"""

from django.core.validators import validate_email
from django.db import transaction

from config.api import Conflicto

from .models import Curso, Inscripcion

Estado = Inscripcion.Estado


@transaction.atomic
def inscribir(curso_id: int, email: str) -> Inscripcion:
    email = email.strip().lower()
    validate_email(email)
    curso = Curso.objects.select_for_update().get(pk=curso_id)
    if curso.inscripciones.filter(email=email).exclude(estado=Estado.BAJA).exists():
        raise Conflicto("Ese correo ya está inscripto.")
    hay_lugar = curso.inscripciones.filter(estado=Estado.CONFIRMADA).count() < curso.cupo
    return curso.inscripciones.create(email=email, estado=Estado.CONFIRMADA if hay_lugar else Estado.ESPERA)


@transaction.atomic
def dar_de_baja(curso_id: int, email: str) -> Inscripcion | None:
    """Devuelve la inscripción que subió desde la lista de espera, si hubo alguna."""
    curso = Curso.objects.select_for_update().get(pk=curso_id)
    actual = curso.inscripciones.filter(email=email.strip().lower()).exclude(estado=Estado.BAJA).first()
    if actual is None:
        raise Conflicto("No hay una inscripción activa con ese correo.")
    libera = actual.estado == Estado.CONFIRMADA
    actual.estado = Estado.BAJA
    actual.save(update_fields=["estado"])
    if not libera or curso.inscripciones.filter(estado=Estado.CONFIRMADA).count() >= curso.cupo:
        return None
    siguiente = curso.inscripciones.filter(estado=Estado.ESPERA).order_by("creada", "id").first()
    if siguiente:
        siguiente.estado = Estado.CONFIRMADA
        siguiente.save(update_fields=["estado"])
    return siguiente
