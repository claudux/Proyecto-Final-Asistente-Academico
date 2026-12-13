"""Eventos JSON del RAG: una traza por consulta y campos de diagnóstico limitados."""

import contextvars
import json
import logging
import sys
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


TRACE_ID = contextvars.ContextVar("rag_trace_id", default=None)
_CAMPOS = frozenset({
    "pregunta_len", "k", "n_recuperados", "n_aceptados", "n_descartados",
    "id_fragmento", "motivos", "ms_embedding", "ms_busqueda", "ms_generacion",
    "ms_total", "tokens_entrada", "tokens_salida", "tokens_razonamiento",
    "tokens_totales", "usd_generacion_estimado", "usd_embeddings",
    "prompt_version", "prompt_sha256", "citas_invalidas", "sin_citas",
    "tipo_error", "estado",
})


class FormatoJSON(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        evento = {
            "timestamp_utc": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "nivel": record.levelname,
            "evento": record.evento,
            "trace_id": record.trace_id,
        }
        evento.update(record.campos)
        return json.dumps(evento, ensure_ascii=False, sort_keys=True)


LOGGER = logging.getLogger("rag.observabilidad")
ARCHIVO_EVENTOS = Path(__file__).resolve().parent / "estado_local" / "eventos_rag.jsonl"


def configurar_logging(flujo=None, *, mostrar_consola=True) -> None:
    """Emite JSON en archivo local y, opcionalmente, en consola o un flujo de prueba."""
    handlers = []
    if flujo is not None or mostrar_consola:
        handler = logging.StreamHandler(flujo if flujo is not None else sys.stderr)
        handler.setFormatter(FormatoJSON())
        handlers.append(handler)
    if flujo is None:
        ARCHIVO_EVENTOS.parent.mkdir(parents=True, exist_ok=True)
        archivo = logging.FileHandler(ARCHIVO_EVENTOS, encoding="utf-8")
        archivo.setFormatter(FormatoJSON())
        handlers.append(archivo)
    for anterior in LOGGER.handlers:
        anterior.close()
    LOGGER.handlers = handlers
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False


@contextmanager
def nueva_traza():
    identificador = f"trace-{uuid.uuid4().hex}"
    token = TRACE_ID.set(identificador)
    try:
        yield identificador
    finally:
        TRACE_ID.reset(token)


def registrar_evento(evento: str, *, nivel: int = logging.INFO, **campos) -> None:
    if TRACE_ID.get() is None:
        raise RuntimeError("No hay una consulta activa para registrar el evento.")
    desconocidos = campos.keys() - _CAMPOS
    if desconocidos:
        raise ValueError(f"Campos de log no permitidos: {sorted(desconocidos)}")
    LOGGER.log(nivel, evento, extra={"evento": evento, "trace_id": TRACE_ID.get(), "campos": campos})
