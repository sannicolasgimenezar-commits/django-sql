from django.db import models
from django.db.models import Q


class Sitio(models.Model):
    nombre = models.CharField(max_length=80)
    url = models.URLField(max_length=500)
    intervalo = models.PositiveIntegerField(default=60, help_text="Segundos entre comprobaciones.")
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre", "id"]
        constraints = [models.CheckConstraint(condition=Q(intervalo__gte=30), name="intervalo_minimo")]

    def __str__(self):
        return self.nombre


class Chequeo(models.Model):
    sitio = models.ForeignKey(Sitio, on_delete=models.CASCADE, related_name="chequeos")
    momento = models.DateTimeField()
    ok = models.BooleanField()
    estado_http = models.PositiveSmallIntegerField(null=True)
    ms = models.PositiveIntegerField(null=True)
    error = models.CharField(max_length=200, blank=True)

    class Meta:
        indexes = [models.Index(fields=["sitio", "-momento"], name="chequeo_por_sitio_y_momento")]

    def __str__(self):
        return f"{self.sitio} {self.momento:%Y-%m-%d %H:%M:%S} {'ok' if self.ok else 'falla'}"


class Incidente(models.Model):
    sitio = models.ForeignKey(Sitio, on_delete=models.CASCADE, related_name="incidentes")
    desde = models.DateTimeField()
    hasta = models.DateTimeField(null=True, blank=True)
    motivo = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-desde"]
        constraints = [
            # La base garantiza un solo incidente abierto por sitio.
            models.UniqueConstraint(fields=["sitio"], condition=Q(hasta__isnull=True), name="un_incidente_abierto"),
        ]

    def __str__(self):
        return f"{self.sitio} desde {self.desde:%Y-%m-%d %H:%M}"
