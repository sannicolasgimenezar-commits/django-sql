from django.urls import path

from . import views

urlpatterns = [
    path("libros/", views.libros),
    path("libros/<int:libro_id>/prestar/", views.prestar),
    path("prestamos/<int:prestamo_id>/devolver/", views.devolver),
    path("prestamos/vencidos/", views.vencidos),
]
