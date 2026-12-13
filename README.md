# Asistente Académico

Consulta indicadores, compara períodos y encuentra definiciones con sus fuentes.
El catálogo y el corpus contienen datos ficticios. Si falta evidencia, el
asistente se abstiene.

## 1. Preparar el entorno

Necesitas Docker con Compose y los puertos **8000** y **8080** libres. Trabaja
desde la raíz del proyecto. Python 3.14 se usa para las pruebas en el equipo.

En PowerShell, copia la configuración una sola vez:

```powershell
Copy-Item .env.example .env
```

En Linux o macOS, usa `cp .env.example .env`. Si el archivo existe, conserva
sus valores. La plantilla configura `SERVICIO_MODO=local` y deja
`GEMINI_API_KEY` vacía. Si los puertos están ocupados, define `API_PORT` e
`INTERFAZ_PORT` en el archivo local.

## 2. Levantar y comprobar en modo local

```powershell
docker compose up -d --build --wait
docker compose ps
```

1. Confirma que los servicios API e interfaz muestran `healthy`.
2. Abre la [interfaz](http://127.0.0.1:8080) y pregunta «¿Qué documento define
   la tasa de retención?». Verás la definición, `FICHA-C` y `03_retencion.md`.
3. Abre [Swagger](http://127.0.0.1:8000/docs) para inspeccionar los endpoints o
   consulta la [referencia HTTP](docs/api.md).

El modo local usa reglas deterministas y permite verificar el flujo sin
credenciales ni cuota del proveedor.

## 3. Activar Gemini y la búsqueda documental

En `.env`, cambia `SERVICIO_MODO` a `gemini` y configura `GEMINI_API_KEY`.
El modelo se selecciona con `GEMINI_MODEL`. Si lo cambias, define las dos
tarifas de generación indicadas en `.env.example`. Este recorrido consume cuota.

```powershell
docker compose build
docker compose run --rm -T api python -m rag.cli indexar
docker compose run --rm -T api python -m rag.cli indexar
docker compose up -d --wait
docker compose exec -T api python -m rag.cli buscar "¿Qué documento define la tasa de retención?"
```

En un volumen nuevo, la primera indexación devuelve `creado` y la segunda,
`reutilizado`, con la misma cantidad de fragmentos. `buscar` muestra los
fragmentos y sus fuentes. Si cambia el corpus, usa
`docker compose exec -T api python -m rag.cli actualizar` antes de consultar.

Repite la consulta de retención desde la interfaz. Comprueba que aparezca
**gemini**, una fuente documental y una traza. Para ver el registro:

```powershell
docker compose exec -T api python -m api.observabilidad
```

El volumen de registros conserva `logs/consultas.jsonl` con el estado,
la traza, las latencias y el consumo informado. Solo la consulta documental
de demostración conserva su texto. Para las demás se guarda su longitud.

## 4. Ejecutar las pruebas

En PowerShell, con Python 3.14:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe generar_api_md.py --comprobar
```

En Linux o macOS, usa `./.venv/bin/python`. Pytest usa modelos y embeddings
simulados. Con Compose activo **en modo local**, ejecuta también
`python verificar_gate.py` desde el entorno virtual. Si cambiaste los puertos,
pasa las direcciones con `--api` y `--interfaz`.

## 5. Detener

```powershell
docker compose down
```

Compose conserva el índice y los registros en sus volúmenes.

## Arquitectura y entrega

- [Arquitectura, flujo y decisiones](docs/arquitectura.md)
- [Evidencia de validación del Gate 3](docs/gate3.md)

**Límites.** Datos ficticios, filtros por patrones y fundamentación parcial.
Algunas cifras y afirmaciones cualitativas requieren revisión humana. El
servicio se publica solo en las interfaces locales del equipo.

## Video demostrativo

La demostración presenta el Asistente Académico y muestra cómo ayuda
a consultar indicadores y definiciones con sus fuentes. Recorre el arranque
con Docker, la consulta documental con Gemini y Chroma, y el registro que
vincula la respuesta con los fragmentos recuperados. También muestra el
bloqueo de una solicitud por el filtro de seguridad, la validación de una
entrada vacía y los límites de la aplicación.

- [Video 1 · Presentación del proyecto final](https://drive.google.com/file/d/1mFh595KFsw_P0cDzN5MjoL4K9B2gnp_m/view?usp=sharing)
- [Video 2 · Preguntas adicionales](https://drive.google.com/file/d/1SbP7t-hlSDPP7sPyDnS6bggnF0RIFVpP/view?usp=sharing)
