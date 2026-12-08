from django.contrib import admin
from django.urls import include, path

from enlaces.views import redirigir
from monitoreo.views import pagina as pagina_de_estado

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/biblioteca/", include("biblioteca.urls")),
    path("api/cursos/", include("inscripciones.urls")),
    path("api/enlaces/", include("enlaces.urls")),
    path("inventario/", include("inventario.urls")),
    path("api/conduit/", include("conduit.urls")),
    path("api/monitoreo/", include("monitoreo.urls")),
    path("estado/", pagina_de_estado, name="estado"),
    path("e/<slug:codigo>", redirigir, name="redirigir"),
]
