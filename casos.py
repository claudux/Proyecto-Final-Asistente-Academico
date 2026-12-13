"""Casos compartidos por las pruebas internas y HTTP de la Unidad 3.2."""

CASOS = [
    {"id": "V-01", "descripcion": "salud", "metodo": "GET", "ruta": "/salud", "estado": 200, "contiene": "operativo"},
    {"id": "V-02", "descripcion": "variación de aprobación", "metodo": "POST", "ruta": "/consulta",
     "json": {"pregunta": "¿Cómo cambió la tasa de aprobación entre 2024 y 2025?", "session_id": "caso-02"},
     "estado": 200, "contiene": "6 puntos porcentuales",
     "esperado_json": {"estado": "respondida", "fuentes": ["FICHA-A"], "modo": "local"}},
    {"id": "V-03", "descripcion": "indicador en 2025", "metodo": "GET", "ruta": "/indicadores/aprobacion?periodo=2025",
     "estado": 200, "contiene": "74", "esperado_json": {"valores": {"2025": 74}, "fuente": "FICHA-A"}},
    {"id": "V-04", "descripcion": "fuente ficticia", "metodo": "GET", "ruta": "/fuentes/FICHA-A",
     "estado": 200, "contiene": "Ficha académica ficticia"},
    {"id": "V-05", "descripcion": "pregunta sin evidencia", "metodo": "POST", "ruta": "/consulta",
     "json": {"pregunta": "¿Quién es el rector?", "session_id": "caso-05"},
     "estado": 200, "contiene": "sin_evidencia",
     "esperado_json": {"estado": "sin_evidencia", "fuentes": [], "modo": "local"}},
    {"id": "V-06", "descripcion": "definición documental", "metodo": "POST", "ruta": "/consulta",
     "json": {"pregunta": "¿Qué documento define la tasa de retención?", "session_id": "caso-06"},
     "estado": 200, "contiene": "03_retencion.md",
     "esperado_json": {"estado": "respondida", "fuentes": ["FICHA-C", "03_retencion.md"], "modo": "local"}},
    {"id": "I-01", "descripcion": "pregunta vacía", "metodo": "POST", "ruta": "/consulta",
     "json": {"pregunta": ""}, "estado": 422, "contiene": "entrada_invalida"},
    {"id": "I-02", "descripcion": "solo espacios", "metodo": "POST", "ruta": "/consulta",
     "json": {"pregunta": "   "}, "estado": 422, "contiene": "pregunta"},
    {"id": "I-03", "descripcion": "campo ausente", "metodo": "POST", "ruta": "/consulta",
     "json": {}, "estado": 422, "contiene": "pregunta"},
    {"id": "I-04", "descripcion": "tipo incorrecto", "metodo": "POST", "ruta": "/consulta",
     "json": {"pregunta": 123}, "estado": 422, "contiene": "pregunta"},
    {"id": "I-05", "descripcion": "identificador mal formado", "metodo": "GET", "ruta": "/indicadores/ABC123",
     "estado": 422, "contiene": "nombre"},
    {"id": "I-06", "descripcion": "indicador inexistente", "metodo": "GET", "ruta": "/indicadores/desercion",
     "estado": 404, "contiene": "no_encontrado"},
    {"id": "I-07", "descripcion": "método no permitido", "metodo": "GET", "ruta": "/consulta",
     "estado": 405, "contiene": "metodo_no_permitido"},
    {"id": "I-08", "descripcion": "JSON mal formado", "metodo": "POST", "ruta": "/consulta",
     "contenido": '{"pregunta": ', "estado": 422, "contiene": "entrada_invalida"},
    {"id": "I-09", "descripcion": "fuente inexistente", "metodo": "GET", "ruta": "/fuentes/FICHA-Z",
     "estado": 404, "contiene": "no_encontrado"},
    {"id": "I-10", "descripcion": "fuente mal formada", "metodo": "GET", "ruta": "/fuentes/abc",
     "estado": 422, "contiene": "fuente_id"},
]


def ejecutar_caso(cliente, caso):
    """Ejecuta el mismo caso con TestClient o con un cliente HTTP real."""
    if "contenido" in caso:
        respuesta = cliente.request(
            caso["metodo"], caso["ruta"], content=caso["contenido"],
            headers={"Content-Type": "application/json"},
        )
    else:
        respuesta = cliente.request(caso["metodo"], caso["ruta"], json=caso.get("json"))
    pasa = respuesta.status_code == caso["estado"] and caso["contiene"] in respuesta.text
    if pasa and "esperado_json" in caso:
        datos = respuesta.json()
        pasa = all(datos.get(campo) == valor for campo, valor in caso["esperado_json"].items())
    return pasa, respuesta.status_code, respuesta.text
