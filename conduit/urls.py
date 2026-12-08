from django.urls import path

from . import views

urlpatterns = [
    path("users", views.registro),
    path("users/login", views.ingreso),
    path("user", views.usuario_actual),
    path("profiles/<str:nombre>", views.perfil),
    path("profiles/<str:nombre>/follow", views.seguir),
    path("articles", views.articulos),
    path("articles/feed", views.feed),
    path("articles/<slug:slug>", views.articulo),
    path("articles/<slug:slug>/favorite", views.favorito),
    path("articles/<slug:slug>/comments", views.comentarios),
    path("articles/<slug:slug>/comments/<int:comentario_id>", views.comentario),
    path("tags", views.etiquetas),
]
