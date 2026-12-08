from django.contrib import admin

from .models import Articulo, Comentario, Etiqueta, Perfil

admin.site.register([Articulo, Comentario, Etiqueta, Perfil])
