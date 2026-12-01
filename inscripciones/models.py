from django.db import models
from django.db.models import Q


class Curso(models.Model):
    nombre = models.CharField(max_length=120)
    cupo = models.PositiveIntegerField()

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(cupo__gte=1), name="cupo_positivo")]

    def __str__(self):
        return self.nombre


class Inscripcion(models.Model):
    class Estado(models.TextChoices):
        CONFIRMADA = "confirmada"
        ESPERA = "espera", "en lista de espera"
        BAJA = "baja", "dada de baja"

    curso = models.ForeignKey(Curso, on_delete=models.CASCADE, related_name="inscripciones")
    email = models.EmailField()
    estado = models.CharField(max_length=12, choices=Estado.choices)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "inscripción"
        verbose_name_plural = "inscripciones"
        ordering = ["creada", "id"]
        constraints = [models.UniqueConstraint(fields=["curso", "email"], condition=~Q(estado="baja"),
                                               name="una_inscripcion_activa")]

    def __str__(self):
        return f"{self.email} en {self.curso}"
