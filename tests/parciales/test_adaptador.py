from types import SimpleNamespace

import pytest

from api import logica
from api.esquemas import RespuestaConsulta


def agente(monkeypatch, estado="respondida", fuentes=None):
    def consultar(pregunta, sesion):
        return {"estado": estado, "output": f"{sesion}: {pregunta}",
                "fuentes": fuentes or [], "trace_id": "traza-ficticia"}

    monkeypatch.setenv("SERVICIO_MODO", "gemini")
    monkeypatch.setattr(logica, "_agente_gemini", lambda: SimpleNamespace(consultar=consultar))


def test_adaptador_conserva_sesion_y_traza(monkeypatch):
    agente(monkeypatch, fuentes=["FICHA-A"])
    respuesta = logica.consultar("Pregunta de prueba", "sesion-1")
    assert respuesta["respuesta"] == "sesion-1: Pregunta de prueba"
    assert respuesta["trace_id"] == "traza-ficticia"


def test_adaptador_expone_el_fallo_sin_respaldo(monkeypatch):
    agente(monkeypatch, "error")
    with pytest.raises(RuntimeError):
        logica.consultar("Pregunta de prueba", "sesion-1")


def test_contrato_del_adaptador(monkeypatch):
    for estado, fuentes in (("respondida", ["FICHA-A"]), ("sin_evidencia", [])):
        agente(monkeypatch, estado, fuentes)
        respuesta = RespuestaConsulta.model_validate(logica.consultar("Pregunta de prueba", "sesion-1"))
        assert respuesta.modo == "gemini"
        assert isinstance(respuesta.trace_id, str)
        assert bool(respuesta.fuentes) == (respuesta.estado == "respondida")
