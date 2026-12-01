from datetime import date, timedelta
from decimal import Decimal

from django.db import IntegrityError, transaction

from config.api import Conflicto

from .models import Ejemplar, Libro, Prestamo, Socio

DIAS_DE_PRESTAMO = 14
MAXIMO_POR_SOCIO = 3
MULTA_DIARIA = Decimal("150.00")


def multa(prestamo: Prestamo, hoy: date) -> Decimal:
    atraso = ((prestamo.devuelto or hoy) - prestamo.vence).days
    return MULTA_DIARIA * max(0, atraso)


def _bloquear_socio(nombre: str) -> None:
    """Retiene la fila de la persona hasta que termine la transacción en curso."""
    fila, _ = Socio.objects.get_or_create(clave=nombre.casefold())
    Socio.objects.select_for_update().get(pk=fila.pk)


@transaction.atomic
def prestar(libro: Libro, socio: str, hoy: date) -> Prestamo:
    # Antes de contar: sin esto, dos pedidos a la vez ven el mismo total y pasan los dos.
    _bloquear_socio(socio)
    abiertos = Prestamo.objects.filter(socio__iexact=socio, devuelto__isnull=True)
    if abiertos.filter(vence__lt=hoy).exists():
        raise Conflicto("El socio tiene préstamos vencidos.")
    if abiertos.count() >= MAXIMO_POR_SOCIO:
        raise Conflicto(f"El socio ya tiene {MAXIMO_POR_SOCIO} préstamos abiertos.")
    ocupados = Prestamo.objects.filter(devuelto__isnull=True).values("ejemplar")
    ejemplar = (Ejemplar.objects.select_for_update().filter(libro=libro).exclude(pk__in=ocupados)
                .order_by("codigo").first())
    if ejemplar is None:
        raise Conflicto("No quedan ejemplares disponibles.")
    try:
        with transaction.atomic():
            return Prestamo.objects.create(ejemplar=ejemplar, socio=socio, desde=hoy,
                                           vence=hoy + timedelta(days=DIAS_DE_PRESTAMO))
    except IntegrityError as exc:
        raise Conflicto("Otra persona se llevó ese ejemplar. Probá de nuevo.") from exc


def devolver(prestamo_id: int, hoy: date) -> Prestamo:
    # El UPDATE con condición es atómico: dos devoluciones simultáneas no pasan las dos.
    cambiados = Prestamo.objects.filter(pk=prestamo_id, devuelto__isnull=True).update(devuelto=hoy)
    if not cambiados:
        raise Conflicto("Ese préstamo no existe o ya fue devuelto.")
    return Prestamo.objects.get(pk=prestamo_id)
