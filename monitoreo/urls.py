from django.urls import path

from . import views

urlpatterns = [
    path("estado/", views.estado),
    path("sitios/", views.crear_sitio),
]
