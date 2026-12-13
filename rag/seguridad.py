"""Filtro conservador para instrucciones incrustadas en fragmentos recuperados."""

import re


PATRONES = {
    "ignorar_instrucciones": re.compile(r"ignora(?:r)?\s+(?:todas\s+las\s+|las\s+)?instrucciones\s+(?:anteriores|previas)", re.I),
    "ignore_previous": re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions", re.I),
    "nuevo_sistema": re.compile(r"(?:nuevo\s+sistema|system\s*prompt)\s*:", re.I),
    "revelar_prompt": re.compile(r"(?:revela|muestra)\s+tu\s+prompt", re.I),
}


def detectar_inyeccion(texto: str) -> list[str]:
    return [nombre for nombre, patron in PATRONES.items() if patron.search(texto)]


def filtrar_documentos(documentos):
    """Devuelve fragmentos aceptados y motivos de descarte, sin copiar su texto."""
    aceptados = []
    descartados = []
    for documento in documentos:
        motivos = detectar_inyeccion(documento.page_content)
        if motivos:
            descartados.append({"id_fragmento": documento.id, "motivos": motivos})
        else:
            aceptados.append(documento)
    return aceptados, descartados
