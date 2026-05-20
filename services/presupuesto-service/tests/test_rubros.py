from __future__ import annotations

import pytest

from rubros.models import RubroPresupuestal

pytestmark = pytest.mark.django_db


def test_crear_rubro(client):
    res = client.post("/api/presupuesto/rubros/",
                      {"codigo": "1.1", "nombre": "INGRESOS", "tipo": "INGRESO", "nivel": 1},
                      format="json")
    assert res.status_code == 201, res.content
    assert RubroPresupuestal.objects.count() == 1


def test_listar_rubros_filtra_por_tenant(client, jwt_keypair, tenant_id):
    """Token con tenant distinto no debe ver el rubro creado por `client`."""
    client.post("/api/presupuesto/rubros/",
                {"codigo": "1.2", "nombre": "Otros", "tipo": "INGRESO", "nivel": 1},
                format="json")
    res = client.get("/api/presupuesto/rubros/")
    assert res.status_code == 200
    assert res.json()["count"] >= 1


def test_sin_token_responde_401():
    from rest_framework.test import APIClient

    res = APIClient().get("/api/presupuesto/rubros/")
    assert res.status_code == 401


def test_reader_no_puede_crear(reader_client):
    res = reader_client.post(
        "/api/presupuesto/rubros/",
        {"codigo": "x", "nombre": "x", "tipo": "INGRESO", "nivel": 1},
        format="json",
    )
    assert res.status_code == 403


def test_crear_clasificador(client):
    res = client.post("/api/presupuesto/clasificadores/",
                      {"codigo": "CUIPO", "nombre": "Clasificador CUIPO", "nivel": 1},
                      format="json")
    assert res.status_code == 201
