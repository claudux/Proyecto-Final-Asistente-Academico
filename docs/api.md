# Referencia de la API

<!-- Generado por generar_api_md.py. -->

API académica de demostración. Los ejemplos se ejecutan en memoria en modo local.
El marcador `<id-generado>` representa una traza distinta en cada consulta.
Con el servicio activo, Swagger está en `/docs` y el contrato en `/openapi.json`.

Un error devuelve `codigo` y `mensaje`. El error 422 incluye `campos`.
Una pregunta válida sin evidencia devuelve HTTP 200 y `sin_evidencia`.

## GET /salud

Comprobar la API.

Esta operación se llama sin parámetros ni cuerpo.

| HTTP | Respuesta |
| --- | --- |
| 200 | Successful Response — `Salud` |
| 500 | Error interno. — `ErrorRespuesta` |

### Salud (HTTP 200)

```http
GET /salud
```

```json
{
  "estado": "operativo",
  "modo": "local",
  "datos": "ficticios",
  "clave_gemini": "sin_clave"
}
```

## POST /consulta

Responder una pregunta académica.

- `pregunta` (JSON, obligatorio). tipo `string`, longitud mínima `3`, longitud máxima `500`, Pregunta académica de 3 a 500 caracteres.
- `session_id` (JSON, opcional). tipo `string`, longitud mínima `1`, longitud máxima `64`, patrón `^[A-Za-z0-9_-]+$`, valor por omisión `demo`, Identificador de sesión sin datos personales.

| HTTP | Respuesta |
| --- | --- |
| 200 | Successful Response — `RespuestaConsulta` |
| 422 | Entrada inválida. — `ErrorRespuesta` |
| 500 | Error interno. — `ErrorRespuesta` |
| 503 | Agente no disponible. — `ErrorRespuesta` |

### Variación de aprobación (HTTP 200)

```http
POST /consulta
Content-Type: application/json

{"pregunta": "¿Cómo cambió la tasa de aprobación entre 2024 y 2025?", "session_id": "caso-02"}
```

```json
{
  "estado": "respondida",
  "respuesta": "tasa de aprobación: 68 % en 2024 y 74 % en 2025; subió 6 puntos porcentuales. Fuente: FICHA-A (ficticia).",
  "fuentes": [
    "FICHA-A"
  ],
  "modo": "local",
  "trace_id": "<id-generado>"
}
```

### Pregunta sin evidencia (HTTP 200)

```http
POST /consulta
Content-Type: application/json

{"pregunta": "¿Quién es el rector?", "session_id": "caso-05"}
```

```json
{
  "estado": "sin_evidencia",
  "respuesta": "No hay información suficiente en las fuentes ficticias para responder.",
  "fuentes": [],
  "modo": "local",
  "trace_id": "<id-generado>"
}
```

### Pregunta vacía (HTTP 422)

```http
POST /consulta
Content-Type: application/json

{"pregunta": ""}
```

```json
{
  "codigo": "entrada_invalida",
  "mensaje": "La petición no cumple el formato esperado.",
  "campos": [
    {
      "campo": "pregunta",
      "problema": "String should have at least 3 characters"
    }
  ],
  "trace_id": "<id-generado>"
}
```

### Agente no disponible (fallo simulado) (HTTP 503)

```http
POST /consulta
Content-Type: application/json

{"pregunta": "¿Cómo cambió la tasa de aprobación entre 2024 y 2025?", "session_id": "caso-02"}
```

```json
{
  "codigo": "servicio_no_disponible",
  "mensaje": "No fue posible completar la consulta."
}
```

### Error interno (fallo simulado) (HTTP 500)

```http
POST /consulta
Content-Type: application/json

{"pregunta": "¿Cómo cambió la tasa de aprobación entre 2024 y 2025?", "session_id": "caso-02"}
```

```json
{
  "codigo": "error_interno",
  "mensaje": "Ocurrió un error inesperado."
}
```

## GET /indicadores/{nombre}

Consultar un indicador ficticio.

- `nombre` (path, obligatorio). tipo `string`, patrón `^[A-Za-zÁÉÍÓÚáéíóúñÑ]+$`
- `periodo` (query, opcional). tipo `integer`, mínimo `2000`, máximo `2100`, Año solicitado.

| HTTP | Respuesta |
| --- | --- |
| 200 | Successful Response — `IndicadorRespuesta` |
| 404 | Recurso inexistente. — `ErrorRespuesta` |
| 422 | Entrada inválida. — `ErrorRespuesta` |
| 500 | Error interno. — `ErrorRespuesta` |

### Indicador en 2025 (HTTP 200)

```http
GET /indicadores/aprobacion?periodo=2025
```

```json
{
  "nombre": "tasa de aprobación",
  "definicion": "Porcentaje de estudiantes aprobados sobre estudiantes evaluados; excluye convalidaciones.",
  "valores": {
    "2025": 74
  },
  "unidad": "porcentaje",
  "fuente": "FICHA-A"
}
```

### Indicador inexistente (HTTP 404)

```http
GET /indicadores/desercion
```

```json
{
  "codigo": "no_encontrado",
  "mensaje": "Indicador o período no disponible en el catálogo ficticio."
}
```

### Identificador mal formado (HTTP 422)

```http
GET /indicadores/ABC123
```

```json
{
  "codigo": "entrada_invalida",
  "mensaje": "La petición no cumple el formato esperado.",
  "campos": [
    {
      "campo": "nombre",
      "problema": "String should match pattern '^[A-Za-zÁÉÍÓÚáéíóúñÑ]+$'"
    }
  ]
}
```

## GET /fuentes/{fuente_id}

Consultar una fuente ficticia.

- `fuente_id` (path, obligatorio). tipo `string`, patrón `^[A-Z]+-[A-Z]$`

| HTTP | Respuesta |
| --- | --- |
| 200 | Successful Response — `FuenteRespuesta` |
| 404 | Recurso inexistente. — `ErrorRespuesta` |
| 422 | Entrada inválida. — `ErrorRespuesta` |
| 500 | Error interno. — `ErrorRespuesta` |

### Fuente ficticia (HTTP 200)

```http
GET /fuentes/FICHA-A
```

```json
{
  "fuente_id": "FICHA-A",
  "descripcion": "Ficha académica ficticia A: indicadores anuales 2024 y 2025."
}
```

### Fuente inexistente (HTTP 404)

```http
GET /fuentes/FICHA-Z
```

```json
{
  "codigo": "no_encontrado",
  "mensaje": "Fuente no disponible en el catálogo ficticio."
}
```

### Fuente mal formada (HTTP 422)

```http
GET /fuentes/abc
```

```json
{
  "codigo": "entrada_invalida",
  "mensaje": "La petición no cumple el formato esperado.",
  "campos": [
    {
      "campo": "fuente_id",
      "problema": "String should match pattern '^[A-Z]+-[A-Z]$'"
    }
  ]
}
```

## Método no permitido

### Método fuera del contrato (HTTP 405)

```http
GET /consulta
```

```json
{
  "codigo": "metodo_no_permitido",
  "mensaje": "Method Not Allowed"
}
```
