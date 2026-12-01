from django.conf import settings
from django.db import models
from django.db.models import Q


class Articulo(models.Model):
    sku = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=120)
    minimo = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "artículo"
        ordering = ["nombre", "id"]

    def __str__(self):
        return f"{self.sku} {self.nombre}"


class Movimiento(models.Model):
    """El stock no se guarda: se calcula sumando movimientos, que quedan como historial."""

    articulo = models.ForeignKey(Articulo, on_delete=models.PROTECT, related_name="movimientos")
    cantidad = models.IntegerField()  # positiva entra, negativa sale
    nota = models.CharField(max_length=200, blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado", "-id"]
        constraints = [models.CheckConstraint(condition=~Q(cantidad=0), name="movimiento_no_nulo")]

    def __str__(self):
        return f"{self.articulo.sku}: {self.cantidad:+}"
