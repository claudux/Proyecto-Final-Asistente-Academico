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
| R10 | Plantilla sin credenciales y exclusión de `.env` del repositorio y del contexto de construcción. |
| R11 | Dos servicios Compose y volúmenes para el índice y las trazas. |
| R12 | Registro JSONL correlacionado con la respuesta. Muestra latencias, tokens y costo estimado cuando corresponde. |
| R13 | [Presentación del proyecto final y video de preguntas adicionales](../README.md#video-demostrativo). |

## Validación de la copia final

| Control | Resultado observado |
| --- | --- |
| Pytest sin proveedor | 89 pruebas aprobadas. |
| Docker Compose de QA | API e interfaz en estado `healthy`, en puertos separados del proyecto de trabajo. |
| HTTP en contenedor | 16 de 16 casos de API y 4 de 4 por la interfaz. OpenAPI disponible. |
| Índice en volumen vacío | Embeddings simulados. 10 documentos y 10 fragmentos creados, 10 al repetir y 2 fragmentos recuperados. |
| JSONL persistente | Consulta local respondida con traza, fuentes y tiempo total. La consulta inválida quedó registrada aparte. Tokens y costo figuran como nulos en modo local. |

### Evidencia de Gemini

El índice real contiene 10 documentos y 10 fragmentos. La tabla recoge las
mediciones de una consulta directa al RAG y de una consulta por la interfaz.

| Recorrido | Resultado observado |
| --- | --- |
| RAG directo desde terminal | Traza `trace-57d06d6ef9424fd8899d1af8b1d4999e`. Recuperó `03_retencion.md:0` y `04_fuentes.md:0`. Generó una respuesta con cita `[1]` válida en 2.455,19 ms. Gemini informó 341 tokens de entrada y 24 de salida. Costo estimado de generación: 0,0001623 USD. |
| Interfaz → API → agente → RAG | Traza `agente-3b80566753614327a2d2c3a4d54cddd0`. Estado `respondida`, fuentes `03_retencion.md` y `FICHA-C`, y tiempo total de 5.240,68 ms. El agente informó 2.464 tokens de entrada y 67 de salida. Costo estimado registrado: 0,0010259 USD. |

## Capturas de la entrega

| Evidencia | Resultado documentado |
| --- | --- |
| Docker | [API e interfaz en estado healthy](respaldo1_pregunta_correcta.png). |
| Índice y búsqueda RAG | [Creación del índice real y recuperación de dos fragmentos](respaldo_observabilidad.png). La suite de QA comprueba que repetir la indexación conserva el número de fragmentos. |
| Consulta válida | [Respuesta en modo Gemini con las fuentes `03_retencion.md` y `FICHA-C`](respaldo_consulta_observabilidad.png). |
| Bloqueo | [Entrada bloqueada por el filtro en modo local](respaldo2_prevencion_inyeccion.png). |
| Validación | [Swagger del proyecto final en el puerto 18000](respaldo_swagger.png). `POST /consulta` con una pregunta vacía devuelve HTTP 422 y el código `entrada_invalida`. |
| Observabilidad | [Respuesta y registro JSONL con el mismo `trace_id`](respaldo_consulta_observabilidad.png). Incluye fragmentos, latencias por etapa, tokens y costo estimado. |

