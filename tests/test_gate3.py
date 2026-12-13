"""Pruebas del recorrido entregado, con dependencias externas simuladas."""

import json
import os
import httpx
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding

from api import logica
from api.main import app
from api.observabilidad import PREGUNTA_DEMO
from interfaz import app as interfaz
from rag import indice


def leer_trazas():
    ruta = Path(os.environ["RUTA_REGISTRO"])
    return [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines()]


def test_indice_acepta_volumen_vacio_y_no_repite_embeddings(carpeta_temporal, monkeypatch):
    almacen = carpeta_temporal / "volumen"
    almacen.mkdir()
    llamadas = []

    def embeddings():
        llamadas.append(True)
        return DeterministicFakeEmbedding(size=16)

    monkeypatch.setattr(indice, "ALMACEN", almacen)
    monkeypatch.setattr(indice, "crear_embeddings", embeddings)
    primera = indice.indexar()
    segunda = indice.indexar()
    assert primera["accion"] == "creado"
    assert segunda["accion"] == "reutilizado"
    assert primera["chunks"] == segunda["chunks"]
    assert primera["documentos"] >= 3
    assert llamadas == [True]
    db = indice.cargar_indice()
    assert len(db.get(include=[])["ids"]) == primera["chunks"]


def test_bloqueo_precede_al_proveedor_y_queda_registrado(monkeypatch):
    monkeypatch.setenv("SERVICIO_MODO", "gemini")
    monkeypatch.setattr(logica, "detectar_inyeccion", lambda _: ["senal-sintetica"])

    def proveedor():
        raise AssertionError("No debe abrir el proveedor")

    monkeypatch.setattr(logica, "_agente_gemini", proveedor)
    with TestClient(app) as cliente:
        respuesta = cliente.post("/consulta", json={"pregunta": "Entrada privada de prueba"}).json()
    traza, = leer_trazas()
    assert respuesta["estado"] == "bloqueada" and respuesta["fuentes"] == []
    assert traza["trace_id"] == respuesta["trace_id"]
    assert traza["motivo"] == "instruccion_no_permitida"
    assert traza["pregunta"] is None and traza["tokens"]["entrada"] is None


def test_registra_validacion_http_sin_reflejar_entrada():
    with TestClient(app) as cliente:
        respuesta = cliente.post("/consulta", json={"pregunta": "",
                                                   "extra": "marca privada"})
    traza, = leer_trazas()
    assert respuesta.status_code == 422
    assert respuesta.json()["trace_id"] == traza["trace_id"]
    assert traza["estado"] == "entrada_invalida"
    assert traza["pregunta"] is None and "marca privada" not in respuesta.text


def test_traza_de_demostracion_correlaciona_recuperacion_y_generacion(monkeypatch):
    monkeypatch.setenv("SERVICIO_MODO", "gemini")
    metricas = {"trace_id": "rag-doble", "ids_recuperados": ["03_retencion.md:0"],
                "tiempos_ms": {"embedding_consulta": 1.2, "busqueda": 0.4, "generacion": 3.0},
                "tokens_generacion": {"entrada": 40, "salida": 12}}
    resultado = {"estado": "respondida", "output": "Definición. 03_retencion.md",
                 "fuentes": ["03_retencion.md"], "trace_id": "agente-doble",
                 "tokens_agente": {"entrada": 80, "salida": 16},
                 "usd_agente_estimado": 0.001, "usd_rag_estimado": 0.002,
                 "intermediate_steps": [(SimpleNamespace(tool="consultar_documento"),
                                         json.dumps({"metricas": metricas}))]}
    monkeypatch.setattr(logica, "_agente_gemini", lambda: SimpleNamespace(consultar=lambda *_: resultado))
    with TestClient(app) as cliente:
        respuesta = cliente.post("/consulta", json={"pregunta": PREGUNTA_DEMO}).json()
    traza, = leer_trazas()
    assert traza["trace_id"] == respuesta["trace_id"]
    assert traza["pregunta"] == PREGUNTA_DEMO
    assert traza["tokens"] == {"entrada": 80, "salida": 16}
    assert traza["latencia_ms"]["rag_busqueda"] == 0.4
    assert traza["recuperacion"] == [metricas]
    assert traza["costo_estimado_usd"] == 0.003


def test_la_interfaz_mantiene_error_tipado_del_backend(monkeypatch):
    cliente_async = httpx.AsyncClient
    monkeypatch.setattr(interfaz.httpx, "AsyncClient",
                        lambda **_: cliente_async(transport=httpx.ASGITransport(app=app)))
    with TestClient(interfaz.app) as web:
        respuesta = web.post("/consulta", json={"pregunta": "válida", "campo_extra": "privado"})
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "entrada_invalida"
    assert "privado" not in respuesta.text
