"""Construcción y carga del índice documental persistente de la Unidad 2.5."""

import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


RAIZ = Path(__file__).resolve().parent.parent
CORPUS = RAIZ / "rag" / "corpus"
ALMACEN = RAIZ / "rag" / "almacen"
COLECCION = "academico_ficticio_v1"
MODELO_EMBEDDING = "gemini-embedding-001"
TAMANO_CHUNK = 500
SOLAPAMIENTO = 50


def cargar_documentos() -> list[Document]:
    """Lee solo Markdown versionado y conserva la ruta de origen para citar."""
    documentos = []
    for ruta in sorted(CORPUS.glob("*.md")):
        texto = ruta.read_text(encoding="utf-8").strip()
        if not texto:
            raise ValueError(f"Documento vacío: {ruta}")
        documentos.append(Document(page_content=texto, metadata={"fuente": ruta.name}))
    if len(documentos) < 8:
        raise ValueError("El corpus necesita al menos ocho documentos no vacíos.")
    return documentos


def preparar_chunks(documentos: list[Document], tamano: int = TAMANO_CHUNK) -> list[Document]:
    """Asigna IDs reproducibles; cada documento mantiene su propia numeración."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=tamano, chunk_overlap=min(SOLAPAMIENTO, tamano - 1))
    chunks = []
    for documento in documentos:
        partes = splitter.split_documents([documento])
        for numero, parte in enumerate(partes):
            if not parte.page_content.strip():
                raise ValueError(f"Chunk vacío en {documento.metadata['fuente']}")
            parte.id = f"{documento.metadata['fuente']}:{numero}"
            chunks.append(parte)
    if len({chunk.id for chunk in chunks}) != len(chunks):
        raise ValueError("Hay IDs de chunks duplicados.")
    return chunks


def huella(documentos: list[Document]) -> str:
    """Detecta cambios del corpus o de la configuración que exigen reindexar."""
    datos = {
        "modelo": MODELO_EMBEDDING,
        "tamano_chunk": TAMANO_CHUNK,
        "solapamiento": SOLAPAMIENTO,
        "documentos": [(d.metadata["fuente"], d.page_content) for d in documentos],
    }
    serializado = json.dumps(datos, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(serializado.encode("utf-8")).hexdigest()


def crear_embeddings() -> GoogleGenerativeAIEmbeddings:
    load_dotenv(RAIZ / ".env")
    clave = os.getenv("GEMINI_API_KEY", "")
    if not clave or clave == "tu_llave_aqui":
        raise ValueError("Configura GEMINI_API_KEY en .env antes de usar embeddings reales.")
    return GoogleGenerativeAIEmbeddings(model=MODELO_EMBEDDING, google_api_key=clave)


def comparar_chunking() -> list[dict]:
    """Comparación local, sin clave ni llamadas a la API."""
    documentos = cargar_documentos()
    resultados = []
    for tamano in (150, TAMANO_CHUNK):
        chunks = preparar_chunks(documentos, tamano)
        resultados.append({
            "tamano": tamano,
            "cantidad": len(chunks),
            "longitudes": [len(c.page_content) for c in chunks],
            "muestra": [(c.id, c.page_content[:100]) for c in chunks[:3]],
        })
    return resultados


@contextmanager
def escritura_indice():
    ALMACEN.mkdir(parents=True, exist_ok=True)
    bloqueo = ALMACEN / ".escritura"
    with bloqueo.open("x"):
        pass
    try:
        yield
    finally:
        bloqueo.unlink()


def escribir_manifiesto(datos):
    temporal = ALMACEN / "manifiesto.tmp"
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    temporal.replace(ALMACEN / "manifiesto.json")


def indexar() -> dict:
    """Prepara un volumen vacío o reutiliza un índice vigente sin nuevos embeddings."""
    with escritura_indice():
        return _indexar()


def _indexar() -> dict:
    documentos = cargar_documentos()
    chunks = preparar_chunks(documentos)
    ids = {chunk.id for chunk in chunks}
    ruta_manifiesto = ALMACEN / "manifiesto.json"
    if ruta_manifiesto.is_file():
        manifiesto = json.loads(ruta_manifiesto.read_text(encoding="utf-8"))
        if manifiesto["huella"] != huella(documentos):
            raise ValueError("El índice cambió. Ejecuta 'actualizar' antes de consultar.")
        db = Chroma(collection_name=COLECCION, persist_directory=str(ALMACEN))
        if set(db.get(include=[])["ids"]) != ids or manifiesto["chunks"] != len(ids):
            raise RuntimeError("El manifiesto y el índice no coinciden.")
        return {**manifiesto, "accion": "reutilizado"}
    if any(ruta.name != ".escritura" for ruta in ALMACEN.iterdir()):
        raise RuntimeError("El volumen contiene un índice sin manifiesto. Usa un volumen limpio.")
    db = Chroma.from_documents(
        documents=chunks,
        embedding=crear_embeddings(),
        ids=[c.id for c in chunks],
        collection_name=COLECCION,
        persist_directory=str(ALMACEN),
    )
    cantidad = len(db.get(include=[])["ids"])
    if cantidad != len(chunks):
        raise RuntimeError(f"Persistencia incompleta: {cantidad} de {len(chunks)} chunks.")
    manifiesto = {
        "huella": huella(documentos),
        "modelo_embedding": MODELO_EMBEDDING,
        "tamano_chunk": TAMANO_CHUNK,
        "solapamiento": SOLAPAMIENTO,
        "documentos": len(documentos),
        "chunks": cantidad,
    }
    escribir_manifiesto(manifiesto)
    return {**manifiesto, "accion": "creado"}


def cargar_indice() -> Chroma:
    """Reabre el índice y rechaza uno vacío o desactualizado."""
    if (ALMACEN / ".escritura").exists():
        raise RuntimeError("El índice se está preparando. Intenta nuevamente al finalizar.")
    ruta_manifiesto = ALMACEN / "manifiesto.json"
    if not ruta_manifiesto.is_file():
        raise FileNotFoundError("No hay índice completo. Ejecuta primero 'indexar'.")
    manifiesto = json.loads(ruta_manifiesto.read_text(encoding="utf-8"))
    if manifiesto["huella"] != huella(cargar_documentos()):
        raise ValueError("El corpus o la configuración cambiaron: ejecuta 'actualizar' o reconstruye el índice.")
    db = Chroma(
        collection_name=COLECCION,
        persist_directory=str(ALMACEN),
        embedding_function=crear_embeddings(),
    )
    if len(db.get(include=[])["ids"]) != manifiesto["chunks"]:
        raise RuntimeError("La cantidad de chunks no coincide con el manifiesto.")
    return db


def actualizar_indice() -> dict:
    """Sincroniza solo chunks nuevos, modificados o retirados del corpus local."""
    with escritura_indice():
        return _actualizar_indice()


def _actualizar_indice() -> dict:
    ruta_manifiesto = ALMACEN / "manifiesto.json"
    if not ruta_manifiesto.is_file():
        raise FileNotFoundError("No hay índice previo. Ejecuta primero 'indexar'.")
    anterior = json.loads(ruta_manifiesto.read_text(encoding="utf-8"))
    if (anterior["modelo_embedding"], anterior["tamano_chunk"], anterior["solapamiento"]) != (
        MODELO_EMBEDDING, TAMANO_CHUNK, SOLAPAMIENTO
    ):
        raise ValueError("Cambió el modelo o el chunking; reconstruye el índice completo.")
    documentos = cargar_documentos()
    chunks = preparar_chunks(documentos)
    db = Chroma(collection_name=COLECCION, persist_directory=str(ALMACEN),
                embedding_function=crear_embeddings())
    almacenados = db.get(include=["documents"])
    actuales = dict(zip(almacenados["ids"], almacenados["documents"]))
    nuevos = {chunk.id: chunk for chunk in chunks}
    retirados = sorted(actuales.keys() - nuevos.keys())
    agregados = sorted(nuevos.keys() - actuales.keys())
    modificados = sorted(identificador for identificador in actuales.keys() & nuevos.keys()
                        if actuales[identificador] != nuevos[identificador].page_content)

    if retirados:
        db.delete(ids=retirados)
    if agregados:
        db.add_documents([nuevos[identificador] for identificador in agregados], ids=agregados)
    if modificados:
        db.update_documents(ids=modificados,
                            documents=[nuevos[identificador] for identificador in modificados])
    cantidad = len(db.get(include=[])["ids"])
    if cantidad != len(chunks):
        raise RuntimeError("La cantidad de chunks tras actualizar no coincide con el corpus.")
    manifiesto = {
        "huella": huella(documentos), "modelo_embedding": MODELO_EMBEDDING,
        "tamano_chunk": TAMANO_CHUNK, "solapamiento": SOLAPAMIENTO,
        "documentos": len(documentos), "chunks": cantidad,
    }
    escribir_manifiesto(manifiesto)
    return {"agregados": len(agregados), "modificados": len(modificados),
            "retirados": len(retirados), "chunks": cantidad,
            "huella_anterior": anterior["huella"], "huella_actual": manifiesto["huella"]}
