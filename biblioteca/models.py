from django.db import models
from django.db.models import Q


class Libro(models.Model):
    titulo = models.CharField(max_length=200)
    autor = models.CharField(max_length=120)
    isbn = models.CharField(max_length=13, unique=True)

    class Meta:
        ordering = ["titulo", "id"]

    def __str__(self):
        return f"{self.titulo} ({self.autor})"


class Ejemplar(models.Model):
    libro = models.ForeignKey(Libro, on_delete=models.CASCADE, related_name="ejemplares")
    codigo = models.CharField(max_length=20, unique=True)

    class Meta:
        verbose_name_plural = "ejemplares"

    def __str__(self):
        return self.codigo


class Prestamo(models.Model):
    ejemplar = models.ForeignKey(Ejemplar, on_delete=models.PROTECT, related_name="prestamos")
    socio = models.CharField(max_length=120)
    desde = models.DateField()
    vence = models.DateField()
    devuelto = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "préstamo"
        constraints = [
            # La base de datos garantiza un único préstamo abierto por ejemplar.
            models.UniqueConstraint(fields=["ejemplar"], condition=Q(devuelto__isnull=True),
                                    name="un_prestamo_abierto_por_ejemplar"),
            models.CheckConstraint(condition=Q(vence__gte=models.F("desde")), name="vence_despues_de_prestar"),
        ]

    def __str__(self):
        return f"{self.ejemplar} a {self.socio}"
