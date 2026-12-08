from django.contrib import admin

from .models import Chequeo, Incidente, Sitio


@admin.register(Sitio)
class SitioAdmin(admin.ModelAdmin):
    list_display = ["nombre", "url", "intervalo", "activo"]
    list_filter = ["activo"]


@admin.register(Chequeo)
class ChequeoAdmin(admin.ModelAdmin):
    """El historial no se edita: es la evidencia de lo que pasó."""

    list_display = ["momento", "sitio", "ok", "estado_http", "ms", "error"]
    list_filter = ["ok", "sitio"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


admin.site.register(Incidente)
