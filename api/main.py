"""Cuatro rutas HTTP para consultar el proyecto académico ficticio."""

import os
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path, Query

from api import logica
from api.errores import registrar
from api.esquemas import (
    Consulta,
    ErrorRespuesta,
    FuenteRespuesta,
    IndicadorRespuesta,
    RespuestaConsulta,
    Salud,
)

app = FastAPI(
    title="Asistente académico ficticio",
    version="1.0.0",
    description="Consulta indicadores y fuentes de demostración. No usar para decisiones reales.",
)
registrar(app)

ERROR_422 = {422: {"model": ErrorRespuesta, "description": "Entrada inválida."}}
ERROR_404_422 = {
    404: {"model": ErrorRespuesta, "description": "Recurso inexistente."},
    **ERROR_422,
}


@app.get(
    "/salud", response_model=Salud, tags=["sistema"], summary="Comprobar la API",
    responses={500: {"model": ErrorRespuesta, "description": "Error interno."}},
)
def salud():
    return Salud(
        estado="operativo",
        modo=logica.modo_consulta(),
        datos="ficticios",
        clave_gemini="configurada" if os.getenv("GEMINI_API_KEY", "").strip() else "sin_clave",
    )


@app.post(
    "/consulta",
    response_model=RespuestaConsulta,
    tags=["consultas"],
    summary="Responder una pregunta académica",
    responses={
        **ERROR_422,
        500: {"model": ErrorRespuesta, "description": "Error interno."},
        503: {"model": ErrorRespuesta, "description": "Agente no disponible."},
    },
)
def consulta(datos: Consulta):
    try:
        return logica.consultar(datos.pregunta, datos.session_id)
    except (RuntimeError, ValueError, OSError):
        raise HTTPException(503, "No fue posible completar la consulta.") from None


@app.get(
    "/indicadores/{nombre}",
    response_model=IndicadorRespuesta,
    tags=["indicadores"],
    summary="Consultar un indicador ficticio",
    responses={**ERROR_404_422, 500: {"model": ErrorRespuesta, "description": "Error interno."}},
)
def consultar_indicador(
    nombre: Annotated[str, Path(pattern=r"^[A-Za-zÁÉÍÓÚáéíóúñÑ]+$", examples=["aprobacion"])],
    periodo: Annotated[int | None, Query(ge=2000, le=2100, description="Año solicitado.")] = None,
):
    resultado = logica.indicador(nombre, periodo)
    if resultado is None:
        raise HTTPException(404, "Indicador o período no disponible en el catálogo ficticio.")
    return resultado


@app.get(
    "/fuentes/{fuente_id}",
    response_model=FuenteRespuesta,
    tags=["fuentes"],
    summary="Consultar una fuente ficticia",
    responses={**ERROR_404_422, 500: {"model": ErrorRespuesta, "description": "Error interno."}},
)
def consultar_fuente(
    fuente_id: Annotated[str, Path(pattern=r"^[A-Z]+-[A-Z]$", examples=["FICHA-A"])],
):
    resultado = logica.fuente(fuente_id)
    if resultado is None:
        raise HTTPException(404, "Fuente no disponible en el catálogo ficticio.")
    return resultado
