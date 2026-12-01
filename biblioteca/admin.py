from django.contrib import admin

from .models import Ejemplar, Libro, Prestamo


class EjemplarEnLinea(admin.TabularInline):
    model = Ejemplar
    extra = 1


@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display = ["titulo", "autor", "isbn"]
    search_fields = ["titulo", "autor", "isbn"]
    inlines = [EjemplarEnLinea]


@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = ["ejemplar", "socio", "desde", "vence", "devuelto"]
    list_filter = ["devuelto"]
    search_fields = ["socio", "ejemplar__codigo"]
