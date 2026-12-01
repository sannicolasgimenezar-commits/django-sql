import json

import pytest


@pytest.fixture
def personal(client, django_user_model):
    """Cliente autenticado como personal."""
    client.force_login(django_user_model.objects.create_user("personal", is_staff=True))
    return client


@pytest.fixture
def enviar():
    return lambda cliente, ruta, datos: cliente.post(ruta, json.dumps(datos), content_type="application/json")
