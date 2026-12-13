"""Adaptación del catálogo existente y del agente del Gate 2."""

import logging
import json
import os
import re
import threading
import time
import unicodedata
from functools import lru_cache
from pathlib import Path
from uuid import uuid4

from api.observabilidad import registrar
from rag.seguridad import detectar_inyeccion
from src.datos_agente_academico import FUENTES, INDICADORES

logger = logging.getLogger("servicio")
_bloqueo_agente = threading.Lock()
_documentos = {
    "aprobacion": "01_aprobacion.md",
    "asistencia": "02_asistencia.md",
    "retencion": "03_retencion.md",
}


def normalizar(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def modo_consulta() -> str:
    modo = os.getenv("SERVICIO_MODO", "local").strip().lower()
    return modo if modo in {"local", "gemini"} else "configuracion_invalida"


def indicador(nombre: str, periodo: int | None = None) -> dict | None:
    clave = normalizar(nombre).removeprefix("tasa de ").strip()
    dato = INDICADORES.get(clave)
    if dato is None:
        return None
    if periodo is not None and periodo not in dato.valores:
        return None
    valores = dato.valores if periodo is None else {periodo: dato.valores[periodo]}
    return {
        "nombre": dato.nombre,
        "definicion": dato.definicion,
        "valores": valores,
        "unidad": "porcentaje",
        "fuente": dato.fuente_id,
    }


def fuente(fuente_id: str) -> dict | None:
    descripcion = FUENTES.get(fuente_id)
    if descripcion is None:
        return None
    return {"fuente_id": fuente_id, "descripcion": descripcion}


def _sin_evidencia() -> dict:
    return {
        "estado": "sin_evidencia",
        "respuesta": "No hay información suficiente en las fuentes ficticias para responder.",
        "fuentes": [],
        "modo": "local",
        "trace_id": None,
    }


def _consulta_local(pregunta: str) -> dict:
    texto = normalizar(pregunta)
    clave = next((nombre for nombre in INDICADORES if nombre in texto), None)
    if clave is None:
        return _sin_evidencia()
    dato = INDICADORES[clave]
    anios = [int(anio) for anio in re.findall(r"\b20\d{2}\b", texto)]
    if any(palabra in texto for palabra in ("documento", "define", "definicion", "significa")):
        documento = _documentos[clave]
        ruta = Path(__file__).resolve().parents[1] / "rag" / "corpus" / documento
        contenido = normalizar(ruta.read_text(encoding="utf-8"))
        if f"tasa de {clave}" not in contenido or normalizar(dato.fuente_id) not in contenido:
            return _sin_evidencia()
        return {
            "estado": "respondida",
            "respuesta": f"{dato.definicion} Documento: {documento}. Fuente: {dato.fuente_id} (ficticia).",
            "fuentes": [dato.fuente_id, documento],
            "modo": "local",
            "trace_id": None,
        }
    comparaciones = ("cambio", "vario", "variacion", "diferencia", "aumento", "entre")
    if len(anios) >= 2 and any(p in texto for p in comparaciones):
        inicial, final = anios[0], anios[1]
        if inicial not in dato.valores or final not in dato.valores:
            return _sin_evidencia()
        diferencia = dato.valores[final] - dato.valores[inicial]
        sentido = "subió" if diferencia > 0 else "bajó" if diferencia < 0 else "no cambió"
        return {
            "estado": "respondida",
            "respuesta": (
                f"{dato.nombre}: {dato.valores[inicial]} % en {inicial} y "
                f"{dato.valores[final]} % en {final}; {sentido} "
                f"{abs(diferencia)} puntos porcentuales. Fuente: {dato.fuente_id} (ficticia)."
            ),
            "fuentes": [dato.fuente_id],
            "modo": "local",
            "trace_id": None,
        }
    if len(anios) == 1 and anios[0] in dato.valores:
        anio = anios[0]
        return {
            "estado": "respondida",
            "respuesta": f"{dato.nombre} en {anio}: {dato.valores[anio]} %. Fuente: {dato.fuente_id} (ficticia).",
            "fuentes": [dato.fuente_id],
            "modo": "local",
            "trace_id": None,
        }
    return _sin_evidencia()


@lru_cache(maxsize=1)
def _agente_gemini():
    from src.agente_academico import AgenteAcademico
    from cliente_gemini.configuracion import Configuracion
    from langchain_google_genai import ChatGoogleGenerativeAI

    config = Configuracion.desde_entorno()
    modelo = ChatGoogleGenerativeAI(model=config.modelo, google_api_key=config.api_key)
    return AgenteAcademico(
        modelo,
        archivo_trazas=Path("rag/estado_local/servicio_gemini.jsonl"),
        tarifas=config.tarifas,
    )


def consultar(pregunta: str, session_id: str) -> dict:
    modo = modo_consulta()
    inicio = time.perf_counter()
    traza = uuid4().hex
    motivo = None
    resultado = {}
    respuesta = {"estado": "error", "fuentes": []}
    etapa = "consulta"
    try:
        if detectar_inyeccion(pregunta):
            motivo = "instruccion_no_permitida"
            etapa = "validacion"
            respuesta = {
                "estado": "bloqueada",
                "respuesta": "Consulta bloqueada por la política de seguridad.",
                "fuentes": [],
            }
        elif modo == "local":
            etapa = "resolucion_local"
            respuesta = _consulta_local(pregunta)
        elif modo == "gemini":
            etapa = "orquestacion"
            with _bloqueo_agente:
                resultado = _agente_gemini().consultar(pregunta, session_id)
            traza = resultado.get("trace_id") or traza
            if resultado["estado"] == "error":
                raise RuntimeError("El agente no completó la consulta")
            respuesta = {
                "estado": resultado["estado"],
                "respuesta": resultado["output"],
                "fuentes": resultado["fuentes"],
            }
        else:
            raise ValueError("SERVICIO_MODO debe ser local o gemini")
        return {**respuesta, "modo": modo, "trace_id": traza}
    except (RuntimeError, ValueError, OSError) as error:
        motivo = type(error).__name__
        raise
    finally:
        total = round((time.perf_counter() - inicio) * 1000, 2)
        tiempos = {etapa: total, "total": total}
        recuperacion = []
        for accion, observacion in resultado.get("intermediate_steps", ()):
            if accion.tool != "consultar_documento":
                continue
            try:
                dato = json.loads(observacion)
                metricas = dato.get("metricas", {})
                if metricas:
                    recuperacion.append(metricas)
                    for nombre, valor in (metricas.get("tiempos_ms") or {}).items():
                        if nombre in {"embedding_consulta", "busqueda", "generacion"} and isinstance(valor, (int, float)):
                            clave = f"rag_{nombre}"
                            tiempos[clave] = round(tiempos.get(clave, 0) + valor, 2)
            except (TypeError, ValueError):
                continue
        costos = [resultado.get(campo) for campo in ("usd_agente_estimado", "usd_rag_estimado")]
        costos_conocidos = [valor for valor in costos if valor is not None]
        registrar(
            trace_id=traza, modo=modo, estado=respuesta["estado"], pregunta=pregunta,
            fuentes=respuesta["fuentes"], tiempos_ms=tiempos,
            tokens=resultado.get("tokens_agente"), recuperacion=recuperacion,
            costo_estimado_usd=round(sum(costos_conocidos), 8) if costos_conocidos else None,
            motivo=motivo,
        )
