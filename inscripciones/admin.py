from django.contrib import admin

from .models import Curso, Inscripcion

admin.site.register(Curso)


@admin.register(Inscripcion)
class InscripcionAdmin(admin.ModelAdmin):
    list_display = ["email", "curso", "estado", "creada"]
    list_filter = ["estado", "curso"]
    # Los cambios de estado pasan por la API para respetar el cupo y la lista de espera.
    readonly_fields = ["curso", "email", "estado"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
