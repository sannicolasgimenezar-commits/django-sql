from django.urls import path

from . import views

urlpatterns = [
    path("", views.pagina),
    path("api/sesion/", views.sesion),
    path("api/articulos/", views.articulos),
    path("api/articulos/<int:articulo_id>/movimientos/", views.movimientos),
]
