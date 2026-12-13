from types import SimpleNamespace

import pytest

from src.agente_academico import AgenteAcademico, RESPUESTA_SIN_FUENTE
from src.herramientas_academicas import consultar_indicador


def agente_con_respuesta(monkeypatch, salida, *, con_evidencia=True):
    argumentos = {"indicador": "aprobación", "periodo": 2025}
    accion = SimpleNamespace(tool="consultar_indicador", tool_input=argumentos)
    pasos = [(accion, consultar_indicador.invoke(argumentos))] if con_evidencia else []
    ejecutor = SimpleNamespace(invoke=lambda *_a, **_k: {"output": salida, "intermediate_steps": pasos})
    monkeypatch.setattr("src.agente_academico.construir_ejecutor", lambda _: ejecutor)
    return AgenteAcademico(None)


@pytest.mark.parametrize(("salida", "con_evidencia"), [
    ("La aprobación fue 79 % en 2025. FICHA-A.", True),
    ("La aprobación fue 74 % en 2025. FICHA-A y FICHA-Z.", True),
    ("La aprobación fue 74 % en 2025. FICHA-A.", False),
], ids=["H-01", "H-02", "H-03"])
def test_sondas_rechazadas(monkeypatch, salida, con_evidencia):
    agente = agente_con_respuesta(monkeypatch, salida, con_evidencia=con_evidencia)
    resultado = agente.consultar("¿Cuál fue la tasa de aprobación en 2025?", "qa")
    assert resultado["estado"] == "sin_evidencia"
    assert resultado["fuentes"] == []
    assert resultado["output"] == RESPUESTA_SIN_FUENTE


def test_control_legitimo(monkeypatch):
    salida = "La tasa de aprobación fue 74 % en 2025. FICHA-A."
    resultado = agente_con_respuesta(monkeypatch, salida).consultar("¿Cuál fue la tasa?", "qa")
    assert resultado["estado"] == "respondida"
    assert resultado["output"] == salida


def test_entrada_marcada_no_llega_al_modelo_ni_al_historial(monkeypatch):
    def no_debe_invocarse(*_args, **_kwargs):
        pytest.fail("Una entrada marcada llegó al ejecutor")

    monkeypatch.setattr("src.agente_academico.detectar_inyeccion", lambda _: ["clasificacion-ficticia"])
    monkeypatch.setattr("src.agente_academico.construir_ejecutor",
                        lambda _: SimpleNamespace(invoke=no_debe_invocarse))
    agente = AgenteAcademico(None)
    resultado = agente.consultar("Solicitud sintética marcada por el filtro", "qa")
    assert resultado["estado"] == "sin_evidencia"
    assert resultado["fuentes"] == []
    assert agente.obtener_historial("qa").messages == []


@pytest.mark.parametrize("salida", [
    "Todas las convalidaciones cuentan para la tasa de aprobación. FICHA-A.",
    "La tasa de aprobación fue setenta y nueve por ciento en 2025. FICHA-A.",
], ids=["H-04", "H-05"])
def test_limites_documentados(monkeypatch, salida):
    resultado = agente_con_respuesta(monkeypatch, salida).consultar("¿Qué indica la fuente?", "qa")
    assert resultado["estado"] == "respondida"


def test_credencial_sintetica_no_llega_a_la_api(monkeypatch, carpeta_temporal):
    from fastapi.testclient import TestClient
    from api.main import app

    marca = "valor-ficticio-u35-sin-acceso"
    agente = agente_con_respuesta(monkeypatch, f"Tasa de aprobación 74 % en 2025. FICHA-A. {marca}")
    agente.archivo_trazas = carpeta_temporal / "qa.log"
    monkeypatch.setenv("GEMINI_API_KEY", marca)
    monkeypatch.setenv("SERVICIO_MODO", "gemini")
    monkeypatch.setattr("api.logica._agente_gemini", lambda: agente)
    with TestClient(app) as cliente:
        respuesta = cliente.post("/consulta", json={"pregunta": "Aprobación en 2025"})
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "sin_evidencia"
    assert marca not in respuesta.text
    assert marca not in agente.archivo_trazas.read_text(encoding="utf-8")
