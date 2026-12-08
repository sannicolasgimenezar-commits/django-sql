from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower


class Perfil(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil")
    email = models.EmailField()
    bio = models.CharField(max_length=300, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(Lower("email"), name="email_unico_sin_importar_mayusculas")]

    def __str__(self):
        return self.usuario.get_username()


class Etiqueta(models.Model):
    nombre = models.CharField(max_length=30, unique=True)

    def __str__(self):
        return self.nombre


class Articulo(models.Model):
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="articulos")
    slug = models.SlugField(max_length=120, unique=True)
    titulo = models.CharField(max_length=120)
    descripcion = models.CharField(max_length=300)
    cuerpo = models.TextField(max_length=20_000)
    etiquetas = models.ManyToManyField(Etiqueta, related_name="articulos", blank=True)
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado", "-id"]

    def __str__(self):
        return self.titulo


class Comentario(models.Model):
    articulo = models.ForeignKey(Articulo, on_delete=models.CASCADE, related_name="comentarios")
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    cuerpo = models.CharField(max_length=2_000)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado", "-id"]

    def __str__(self):
        return f"{self.autor} en {self.articulo}"


class Favorito(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favoritos")
    articulo = models.ForeignKey(Articulo, on_delete=models.CASCADE, related_name="favoritos")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["usuario", "articulo"], name="un_favorito_por_usuario")]

    def __str__(self):
        return f"{self.usuario} ♥ {self.articulo}"


class Seguimiento(models.Model):
    seguidor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="siguiendo")
    seguido = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="seguidores")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["seguidor", "seguido"], name="un_seguimiento_por_par"),
            models.CheckConstraint(condition=~Q(seguidor=F("seguido")), name="no_seguirse_a_si_mismo"),
        ]

    def __str__(self):
        return f"{self.seguidor} → {self.seguido}"
