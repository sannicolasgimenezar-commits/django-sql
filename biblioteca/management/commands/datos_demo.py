from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from biblioteca.models import Libro
from inscripciones.models import Curso
from inventario.models import Articulo, Movimiento

LIBROS = [("Rayuela", "Julio Cortázar"), ("Ficciones", "Jorge Luis Borges"), ("Zama", "Antonio Di Benedetto")]
CURSOS = [("SQL desde cero", 20), ("Django para principiantes", 2)]
ARTICULOS = [("YER-1", "Yerba 1 kg", 10, 40), ("CAF-1", "Café en grano", 5, 3), ("AZU-1", "Azúcar 1 kg", 8, 25)]


class Command(BaseCommand):
    help = "Carga datos de ejemplo. Se puede ejecutar más de una vez."

    @transaction.atomic
    def handle(self, *args, **options):
        # Usuario sin contraseña: solo firma los movimientos de ejemplo, no puede iniciar sesión.
        autor, nuevo = get_user_model().objects.get_or_create(username="datos-demo")
        if nuevo:
            autor.set_unusable_password()
            autor.save()
        for n, (titulo, escritor) in enumerate(LIBROS, 1):
            libro, _ = Libro.objects.get_or_create(isbn=f"97800000000{n:02d}",
                                                   defaults={"titulo": titulo, "autor": escritor})
            for copia in (1, 2):
                libro.ejemplares.get_or_create(codigo=f"DEMO-{n}-{copia}")
        for nombre, cupo in CURSOS:
            Curso.objects.get_or_create(nombre=nombre, defaults={"cupo": cupo})
        for sku, nombre, minimo, stock in ARTICULOS:
            articulo, creado = Articulo.objects.get_or_create(sku=sku, defaults={"nombre": nombre, "minimo": minimo})
            if creado:
                Movimiento.objects.create(articulo=articulo, cantidad=stock, nota="Stock inicial", usuario=autor)
        self.stdout.write(self.style.SUCCESS("Datos de ejemplo listos."))
