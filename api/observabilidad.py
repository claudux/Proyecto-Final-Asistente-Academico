"""Registro persistente de la API sin copiar preguntas libres ni credenciales."""

import json
import os
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

PREGUNTA_DEMO = "¿Qué documento define la tasa de retención?"
_bloqueo = Lock()


def ruta_registro():
    return Path(os.getenv("RUTA_REGISTRO", "logs/consultas.jsonl"))


def registrar(*, trace_id, modo, estado, pregunta=None, fuentes=(), tiempos_ms=None,
              tokens=None, costo_estimado_usd=None, motivo=None, recuperacion=()):
    datos = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "trace_id": trace_id,
        "modo": modo,
        "estado": estado,
        "pregunta": PREGUNTA_DEMO if pregunta == PREGUNTA_DEMO else None,
        "pregunta_len": len(pregunta) if pregunta is not None else None,
        "fuentes": list(fuentes),
        "latencia_ms": tiempos_ms or {},
        "tokens": tokens if tokens is not None else {"entrada": None, "salida": None},
        "costo_estimado_usd": costo_estimado_usd,
        "motivo": motivo,
        "recuperacion": list(recuperacion),
    }
    ruta = ruta_registro()
    with _bloqueo:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with ruta.open("a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(datos, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    ruta = ruta_registro()
    if not ruta.is_file():
        raise SystemExit("Aún no hay consultas registradas.")
    with ruta.open(encoding="utf-8") as archivo:
        for linea in deque(archivo, maxlen=3):
            print(linea.rstrip())
