from django.urls import path

from . import views

urlpatterns = [
    path("", views.cursos),
    path("<int:curso_id>/inscribir/", views.inscribir),
    path("<int:curso_id>/baja/", views.baja),
]
