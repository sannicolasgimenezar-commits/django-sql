from django.db import models


class Enlace(models.Model):
    codigo = models.CharField(max_length=32, unique=True)
    destino = models.URLField(max_length=2000)
    creado = models.DateTimeField(auto_now_add=True)
    vence = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.codigo


class VisitasDiarias(models.Model):
    """Solo cuenta visitas por día: no guarda direcciones IP ni datos de quien visita."""

    enlace = models.ForeignKey(Enlace, on_delete=models.CASCADE, related_name="dias")
    dia = models.DateField()
    cantidad = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name_plural = "visitas diarias"
        constraints = [models.UniqueConstraint(fields=["enlace", "dia"], name="un_contador_por_dia")]

    def __str__(self):
        return f"{self.enlace} {self.dia}: {self.cantidad}"
