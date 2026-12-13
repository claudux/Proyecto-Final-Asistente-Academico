# Arquitectura y decisiones

```mermaid
flowchart LR
    navegador["Navegador · HTML, CSS y JavaScript"] --> interfaz["Interfaz · FastAPI y httpx · 8080"]
    interfaz --> api["API · FastAPI y Pydantic · 8000"]
    api --> local["Modo local · Catálogo y corpus ficticios"]
    api --> agente["Modo Gemini · Agente LangChain"]
    agente --> catalogo["Herramientas de indicadores y fuentes"]
    agente --> rag["Herramienta documental · RAG"]
    rag --> chroma["Chroma · Volumen de índice"]
    rag --> gemini["Gemini · Embeddings y generación"]
    agente --> gemini
    api --> trazas["JSONL · Volumen de registros"]
```

## Flujo de una consulta

```mermaid
flowchart TD
    entrada["POST /consulta"] --> validacion{"Contrato válido"}
    validacion -- No --> error["422 con código y traza"]
    validacion -- Sí --> seguridad{"Filtro de entrada"}
    seguridad -- Marca --> bloqueo["Bloqueo antes del modelo"]
    seguridad -- Acepta --> modo{"Modo configurado"}
    modo -- local --> local["Consulta determinista"]
    modo -- gemini --> agente["El agente selecciona una herramienta"]
    agente -- Cifras --> datos["Catálogo ficticio"]
    agente -- Documento --> rag["Recupera, filtra y delimita fragmentos"]
    rag --> generacion["Gemini genera con citas"]
    datos --> revision["Comprueba fuentes observadas y afirmaciones detectables"]
    generacion --> revision
    revision --> salida["Respuesta con fuente o abstención"]
    local --> salida
    bloqueo --> log["JSONL con traza y estado"]
    error --> log
    salida --> log
```

| Decisión | Justificación y costo |
| --- | --- |
| Agente y RAG | El agente elige herramientas para consultar el catálogo o buscar documentos. RAG recupera evidencia verificable. Las consultas documentales requieren un índice y una llamada adicional de generación. |
| Gemini Flash-Lite | Modelo de chat configurable, elegido para el prototipo por su equilibrio entre rapidez y costo. El costo se estima con las tarifas configuradas y el consumo informado. |
| Chroma con fragmentos de 500 caracteres y solapamiento de 50 | Conserva definiciones breves con contexto y usa IDs por documento y posición para evitar duplicados. |
| Recuperación con `k=2` | Entrega contexto acotado. Una pregunta que requiera más documentos puede necesitar ampliar ese valor y volver a medir la recuperación. |
| Dos modos y dos servicios | El modo local permite repetir QA sin proveedor. El modo Gemini integra la generación. Separar interfaz y API permite usar Swagger o el navegador. |
| Registro con datos mínimos | Se conserva la pregunta ficticia usada en la demo. Para las demás se registra su longitud. El costo de embeddings queda sin medición. |

El filtro separa roles, delimita los fragmentos recuperados y revisa los
patrones antes de invocar al modelo. El control de fuentes y cifras reduce
errores comprobables con reglas. La revisión semántica sigue siendo humana.
