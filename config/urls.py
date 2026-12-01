from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/biblioteca/", include("biblioteca.urls")),
    path("api/cursos/", include("inscripciones.urls")),
    path("inventario/", include("inventario.urls")),
]
