import pytest

from api import logica


def test_modo_por_defecto_sin_entorno(monkeypatch):
    monkeypatch.delenv("SERVICIO_MODO", raising=False)
    assert logica.modo_consulta() == "local"


def test_rechaza_modo_desconocido(monkeypatch):
    monkeypatch.setenv("SERVICIO_MODO", "desconocido")
    with pytest.raises(ValueError, match="SERVICIO_MODO"):
        logica.consultar("Pregunta de prueba", "sesion")


def test_contrato_de_los_modos_normalizados(monkeypatch):
    for entrada, salida in ((" LOCAL ", "local"), ("Gemini", "gemini"), ("", "configuracion_invalida")):
        monkeypatch.setenv("SERVICIO_MODO", entrada)
        assert logica.modo_consulta() == salida
