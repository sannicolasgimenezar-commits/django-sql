from django.contrib import admin
from django.urls import include, path

from enlaces.views import redirigir

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/biblioteca/", include("biblioteca.urls")),
    path("api/cursos/", include("inscripciones.urls")),
    path("api/enlaces/", include("enlaces.urls")),
    path("inventario/", include("inventario.urls")),
    path("e/<slug:codigo>", redirigir, name="redirigir"),
]
