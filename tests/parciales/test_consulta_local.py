from api.esquemas import RespuestaConsulta
from api.logica import _consulta_local


def test_una_definicion_cita_el_documento():
    respuesta = _consulta_local("¿Qué documento define la tasa de retención?")
    assert respuesta["fuentes"] == ["FICHA-C", "03_retencion.md"]


def test_un_periodo_fuera_del_catalogo_no_inventa_cifras():
    assert _consulta_local("¿Cuál fue la tasa de aprobación en 2026?")["estado"] == "sin_evidencia"


def test_variacion_conserva_el_orden_de_los_periodos():
    respuesta = _consulta_local("¿Cuál fue la variación de retención de 2025 a 2024?")
    assert "bajó 2 puntos porcentuales" in respuesta["respuesta"]
    assert respuesta["fuentes"] == ["FICHA-C"]


def test_diferencia_cita_la_fuente_del_indicador():
    respuesta = _consulta_local("¿Qué diferencia hubo en asistencia de 2024 a 2025?")
    assert "subió 3 puntos porcentuales" in respuesta["respuesta"]
    assert respuesta["fuentes"] == ["REG-B"]


def test_contrato_en_respuesta_y_abstencion():
    for pregunta in ("Aprobación en 2025", "¿Quién es el rector?"):
        respuesta = RespuestaConsulta.model_validate(_consulta_local(pregunta))
        assert respuesta.modo == "local"
        assert respuesta.trace_id is None
        assert bool(respuesta.fuentes) == (respuesta.estado == "respondida")
