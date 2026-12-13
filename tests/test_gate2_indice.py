"""La actualización incremental cambia solo los chunks necesarios."""

import json

import pytest
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding

import rag.indice as indice


def test_rechaza_indice_desactualizado_antes_de_preparar_embeddings(carpeta_temporal, monkeypatch):
    monkeypatch.setattr(indice, "ALMACEN", carpeta_temporal)
    (carpeta_temporal / "manifiesto.json").write_text('{"huella": "anterior"}', encoding="utf-8")
    monkeypatch.setattr(indice, "cargar_documentos", lambda: [])
    monkeypatch.setattr(indice, "crear_embeddings", lambda: pytest.fail("Índice inválido llegó al proveedor"))
    with pytest.raises(ValueError, match="corpus o la configuración cambiaron"):
        indice.cargar_indice()


def test_actualizar_indice_agrega_modifica_y_retira(carpeta_temporal, monkeypatch):
    almacen = carpeta_temporal / "indice"
    almacen.mkdir()
    documentos = [
        Document(page_content="Aprobación nueva", metadata={"fuente": "01.md"}),
        Document(page_content="Retención", metadata={"fuente": "03.md"}),
    ]
    monkeypatch.setattr(indice, "ALMACEN", almacen)
    monkeypatch.setattr(indice, "cargar_documentos", lambda: documentos)
    monkeypatch.setattr(indice, "crear_embeddings", lambda: object())
    (almacen / "manifiesto.json").write_text(json.dumps({
        "huella": "anterior", "modelo_embedding": indice.MODELO_EMBEDDING,
        "tamano_chunk": indice.TAMANO_CHUNK, "solapamiento": indice.SOLAPAMIENTO,
    }), encoding="utf-8")

    class ChromaSimulada:
        def __init__(self):
            self.datos = {"01.md:0": "Aprobación anterior", "02.md:0": "Documento retirado"}

        def get(self, include):
            return {"ids": list(self.datos),
                    "documents": list(self.datos.values()) if "documents" in include else None}

        def delete(self, ids):
            for identificador in ids:
                del self.datos[identificador]

        def add_documents(self, docs, ids):
            self.datos.update({identificador: doc.page_content for identificador, doc in zip(ids, docs)})

        def update_documents(self, ids, documents):
            self.add_documents(documents, ids)

    db = ChromaSimulada()
    monkeypatch.setattr(indice, "Chroma", lambda **kwargs: db)
    resultado = indice.actualizar_indice()
    assert (resultado["agregados"], resultado["modificados"], resultado["retirados"]) == (1, 1, 1)
    assert db.datos == {"01.md:0": "Aprobación nueva", "03.md:0": "Retención"}
    assert json.loads((almacen / "manifiesto.json").read_text(encoding="utf-8"))["huella"] == indice.huella(documentos)


def test_actualizacion_persiste_en_chroma_real_sin_api(carpeta_temporal, monkeypatch):
    documentos = [
        Document(page_content="Aprobación original", metadata={"fuente": "01.md"}),
        Document(page_content="Asistencia", metadata={"fuente": "02.md"}),
    ]
    monkeypatch.setattr(indice, "ALMACEN", carpeta_temporal / "chroma")
    monkeypatch.setattr(indice, "cargar_documentos", lambda: documentos)
    monkeypatch.setattr(indice, "crear_embeddings", lambda: DeterministicFakeEmbedding(size=16))
    indice.indexar()
    documentos[:] = [
        Document(page_content="Aprobación revisada", metadata={"fuente": "01.md"}),
        Document(page_content="Retención", metadata={"fuente": "03.md"}),
    ]
    resultado = indice.actualizar_indice()
    assert (resultado["agregados"], resultado["modificados"], resultado["retirados"]) == (1, 1, 1)
    almacenados = indice.cargar_indice().get(include=["documents"])
    assert dict(zip(almacenados["ids"], almacenados["documents"])) == {
        "01.md:0": "Aprobación revisada", "03.md:0": "Retención",
    }
