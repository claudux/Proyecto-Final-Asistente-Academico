"""Controles acotados para el catálogo ficticio y las fuentes observadas."""

import re
import unicodedata

from src.datos_agente_academico import INDICADORES

_FUENTE = re.compile(r"\b(?:FICHA|REG)-[A-Z0-9]+\b", re.I)
_VALOR_ANIO = re.compile(r"(?<![\d.,])(\d+(?:[.,]\d+)?)\s*%\s+en\s+(20\d{2})\b")
_ANIO_VALOR = re.compile(r"\b(20\d{2})\s*:\s*(\d+(?:[.,]\d+)?)\s*%")


def contradiccion(respuesta, fuentes, pasos):
    """Devuelve un código al detectar una fuente inventada o una cifra contradictoria."""
    citas = {cita.upper() for cita in _FUENTE.findall(respuesta)}
    if citas - {fuente.upper() for fuente in fuentes}:
        return "fuente_no_observada"

    indicadores = set()
    for accion, observacion in pasos:
        if accion.tool not in {"consultar_indicador", "calcular_variacion"}:
            continue
        if not isinstance(accion.tool_input, dict):
            continue
        nombre = unicodedata.normalize("NFKD", str(accion.tool_input.get("indicador", "")).casefold())
        clave = "".join(c for c in nombre if not unicodedata.combining(c)).strip()
        dato = INDICADORES.get(clave)
        if dato and f"Fuente: {dato.fuente_id}" in str(observacion):
            indicadores.add(clave)
    if len(indicadores) != 1:
        return None

    dato = INDICADORES[indicadores.pop()]
    pares = [(anio, valor) for valor, anio in _VALOR_ANIO.findall(respuesta)]
    pares.extend(_ANIO_VALOR.findall(respuesta))
    if any(dato.valores.get(int(anio)) != float(valor.replace(",", ".")) for anio, valor in pares):
        return "cifra_contradictoria"
    return None
