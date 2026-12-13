"""Forma única de los errores HTTP sin reflejar los valores recibidos."""

import logging
from uuid import uuid4

from api.observabilidad import registrar as registrar_consulta
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("servicio")
CODIGOS = {404: "no_encontrado", 405: "metodo_no_permitido", 503: "servicio_no_disponible"}


def error(estado: int, codigo: str, mensaje: str, **extra) -> JSONResponse:
    return JSONResponse(status_code=estado, content={"codigo": codigo, "mensaje": mensaje, **extra})


async def entrada_invalida(request, exc: RequestValidationError):
    campos = []
    for fallo in exc.errors():
        partes = [parte for parte in fallo["loc"][1:] if isinstance(parte, str)]
        campos.append({"campo": ".".join(partes) or "cuerpo", "problema": fallo["msg"]})
    extra = {}
    if request.method == "POST" and request.url.path == "/consulta":
        from api.logica import modo_consulta

        traza = uuid4().hex
        registrar_consulta(trace_id=traza, modo=modo_consulta(), estado="entrada_invalida",
                           motivo="contrato_http")
        extra["trace_id"] = traza
    return error(422, "entrada_invalida", "La petición no cumple el formato esperado.", campos=campos, **extra)


async def error_http(request, exc: StarletteHTTPException):
    codigo = CODIGOS.get(exc.status_code, f"http_{exc.status_code}")
    return error(exc.status_code, codigo, str(exc.detail))


async def error_interno(request, exc: Exception):
    logger.error("error interno en método %s: %s", request.method, type(exc).__name__)
    return error(500, "error_interno", "Ocurrió un error inesperado.")


def registrar(app):
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(Exception, error_interno)
