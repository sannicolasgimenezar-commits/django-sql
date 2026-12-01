import pytest
from django.core.management import call_command

from biblioteca.models import Ejemplar
from inventario.models import Movimiento


@pytest.mark.django_db
def test_datos_demo_se_puede_repetir():
    call_command("datos_demo")
    call_command("datos_demo")
    assert Ejemplar.objects.count() == 6
    assert Movimiento.objects.count() == 3
