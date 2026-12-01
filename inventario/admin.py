from django.contrib import admin

from .models import Articulo, Movimiento

admin.site.register(Articulo)


@admin.register(Movimiento)
class MovimientoAdmin(admin.ModelAdmin):
    """El historial es de solo lectura: un error se corrige con un movimiento nuevo."""

    list_display = ["creado", "articulo", "cantidad", "usuario", "nota"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
