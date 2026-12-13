# Gate 3 · Evidencia de entrega

## Correspondencia con la rúbrica

| ID | Evidencia |
| --- | --- |
| R1 | README con arranque local y consulta desde el navegador. |
| R2 | `src/agente_academico.py` usa un modelo de chat, ChatPromptTemplate y herramientas LangChain. |
| R3 | Agente y RAG. Flujo y decisiones en [arquitectura](arquitectura.md). |
| R4 | Roles separados en el agente y el cliente, con salida de texto. |
| R5 | Filtro de entrada y fragmentos, contexto delimitado y prueba de bloqueo previo al proveedor. |
| R6 | Diez documentos ficticios, prueba de indexación repetible y búsqueda con fragmentos. |
| R7 | `api/main.py`, Swagger, Pydantic y [referencia HTTP](api.md). |
| R8 | Suite pytest con modelos y embeddings simulados. |
| R9 | README, diagramas y decisiones sobre agente, RAG, modelo, fragmentos y `k`. |
| R10 | Plantilla sin credenciales. Queda revisar los archivos incluidos y su historial al publicar. |
| R11 | Dos servicios Compose y volúmenes para el índice y las trazas. |
| R12 | Registro JSONL correlacionado con la respuesta. Muestra latencias, tokens y costo estimado cuando corresponde. |
| R13 | Video de dos minutos. Enlace pendiente de grabación y publicación. |

## Validación de la copia final

| Control | Resultado observado |
| --- | --- |
| Pytest sin proveedor | 89 pruebas aprobadas. |
| Docker Compose de QA | API e interfaz en estado `healthy`, en puertos separados del proyecto de trabajo. |
| HTTP en contenedor | 16 de 16 casos de API y 4 de 4 por la interfaz. OpenAPI disponible. |
| Índice en volumen vacío | Embeddings simulados. 10 documentos y 10 fragmentos creados, 10 al repetir y 2 fragmentos recuperados. |
| JSONL persistente | Consulta local respondida con traza, fuentes y tiempo total. La consulta inválida quedó registrada aparte. Tokens y costo figuran como nulos en modo local. |

### Evidencia de Gemini

El índice real contiene 10 documentos y 10 fragmentos. Una primera consulta
por la interfaz terminó en `sin_evidencia`. En una ejecución posterior, el
JSONL confirmó la respuesta documental. Las mediciones siguientes pertenecen
a corridas distintas.

| Recorrido | Resultado observado |
| --- | --- |
| RAG directo desde terminal | Traza `trace-57d06d6ef9424fd8899d1af8b1d4999e`. Recuperó `03_retencion.md:0` y `04_fuentes.md:0`. Generó una respuesta con cita `[1]` válida en 2.455,19 ms. Gemini informó 341 tokens de entrada y 24 de salida. Costo estimado de generación: 0,0001623 USD. |
| Interfaz → API → agente → RAG | Traza `agente-3b80566753614327a2d2c3a4d54cddd0`. Estado `respondida`, fuentes `03_retencion.md` y `FICHA-C`, y tiempo total de 5.240,68 ms. El agente informó 2.464 tokens de entrada y 67 de salida. Costo estimado registrado: 0,0010259 USD. |

## Seis capturas de respaldo

| Evidencia | Estado |
| --- | --- |
| Docker | [API e interfaz en estado healthy](respaldo1_pregunta_correcta.png). |
| Índice y búsqueda RAG | [Creación del índice real y recuperación de dos fragmentos](respaldo_observabilidad.png). La repetición sin duplicados está cubierta por QA. Falta su captura en el volumen real. |
| Consulta válida | [Respuesta en modo Gemini con las fuentes `03_retencion.md` y `FICHA-C`](respaldo_consulta_observabilidad.png). |
| Bloqueo | [Entrada bloqueada por el filtro en modo local](respaldo2_prevencion_inyeccion.png). |
| Validación | [Swagger del proyecto final en el puerto 18000](respaldo_swagger.png). `POST /consulta` con una pregunta vacía devuelve HTTP 422 y el código `entrada_invalida`. |
| Observabilidad | [Respuesta y registro JSONL con el mismo `trace_id`](respaldo_consulta_observabilidad.png). Incluye fragmentos, latencias por etapa, tokens y costo estimado. |

La salida de pytest puede acompañar como evidencia adicional. Enmarca la
terminal para excluir la configuración local y las credenciales.

## Video de dos minutos

| Tiempo | Qué mostrar |
| --- | --- |
| 0:00–0:18 | Problema, público y utilidad del asistente. |
| 0:18–0:40 | Arranque de Docker. Explicar HTML/CSS/JavaScript, FastAPI, LangChain, Gemini y Chroma. |
| 0:40–1:10 | Consulta documental sobre retención. Explicar que RAG recupera fragmentos y permite citar su procedencia. |
| 1:10–1:27 | Prueba defensiva controlada. Mostrar el estado `bloqueada`. |
| 1:27–1:43 | Enviar una pregunta vacía desde Swagger y mostrar el 422. |
| 1:43–2:00 | Mostrar la traza JSONL. Cerrar con el carácter ficticio de los datos y la revisión humana de afirmaciones dudosas. |

Ensaya con las imágenes construidas y el índice listo. Para el video,
arranca con `docker compose up -d --wait`. El proceso de indexación queda
respaldado por su propia captura.
