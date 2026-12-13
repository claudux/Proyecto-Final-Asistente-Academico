"""Pruebas internas de las mismas peticiones usadas por el cliente externo."""

import pytest
from fastapi.testclient import TestClient

from casos import CASOS, ejecutar_caso
from api.main import app


def test_salud_informa_configuracion_sin_revelar_clave(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba-no-real")
    respuesta = TestClient(app).get("/salud")
    assert respuesta.status_code == 200
    assert respuesta.json()["clave_gemini"] == "configurada"
    assert "clave-de-prueba-no-real" not in respuesta.text


@pytest.fixture(autouse=True)
def modo_local(monkeypatch):
    monkeypatch.setenv("SERVICIO_MODO", "local")


@pytest.mark.parametrize("caso", CASOS, ids=[caso["id"] for caso in CASOS])
def test_tabla_de_casos(caso):
    with TestClient(app) as cliente:
        pasa, estado, cuerpo = ejecutar_caso(cliente, caso)
    assert pasa, f"{caso['id']}: esperado {caso['estado']}, obtenido {estado}; {cuerpo}"


def test_contrato_y_errores_documentados():
    with TestClient(app) as cliente:
        esquema = cliente.get("/openapi.json").json()
    assert len(esquema["paths"]) == 4
    assert {"200", "422", "503"} <= set(esquema["paths"]["/consulta"]["post"]["responses"])
    assert {"200", "404", "422"} <= set(esquema["paths"]["/indicadores/{nombre}"]["get"]["responses"])


def test_abstencion_no_inventa_fuentes():
    with TestClient(app) as cliente:
        respuesta = cliente.post("/consulta", json={"pregunta": "¿Quién es el rector?"})
    assert respuesta.json()["estado"] == "sin_evidencia"
    assert respuesta.json()["fuentes"] == []


def test_error_no_repite_valor_recibido():
    secreto_de_prueba = "alumna@example.com"
    with TestClient(app) as cliente:
        respuesta = cliente.post("/consulta", json={"pregunta": secreto_de_prueba, "dato_extra": "privado"})
    assert respuesta.status_code == 422
    assert secreto_de_prueba not in respuesta.text
    assert "privado" not in respuesta.text


def test_error_interno_uniforme_y_sin_detalles(monkeypatch):
    def fallar(*_args):
        raise RuntimeError("dato interno privado")

    monkeypatch.setattr("api.logica.consultar", fallar)
    with TestClient(app) as cliente:
        respuesta = cliente.post("/consulta", json={"pregunta": "Consulta válida"})
    assert respuesta.status_code == 503
    assert respuesta.json()["codigo"] == "servicio_no_disponible"
    assert "dato interno privado" not in respuesta.text


def test_error_inesperado_devuelve_500_sin_detalles(monkeypatch):
    def fallar(*_args):
        raise KeyError("dato interno privado")

    monkeypatch.setattr("api.logica.consultar", fallar)
    with TestClient(app, raise_server_exceptions=False) as cliente:
        respuesta = cliente.post("/consulta", json={"pregunta": "Consulta válida"})
    assert respuesta.status_code == 500
    assert respuesta.json()["codigo"] == "error_interno"
    assert "dato interno privado" not in respuesta.text
