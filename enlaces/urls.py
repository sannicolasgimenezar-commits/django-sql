from django.urls import path

from . import views

urlpatterns = [
    path("", views.crear),
    path("<slug:codigo>/estadisticas/", views.estadisticas),
]
