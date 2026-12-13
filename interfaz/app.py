"""Interfaz mínima para consultar la API por la red interna de Compose."""

import os

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse


app = FastAPI(title="Interfaz del asistente académico")
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")


@app.get("/salud")
def salud():
    return {"estado": "operativo"}


@app.get("/", response_class=HTMLResponse)
def inicio():
    return """<!doctype html><html lang="es"><meta charset="utf-8">
<title>Asistente Académico</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font:1rem system-ui;background:#f4f7fb;color:#15243b;max-width:48rem;margin:3rem auto;padding:0 1rem}
main{box-sizing:border-box;background:#fff;border:1px solid #d3e0ee;padding:clamp(1rem,4vw,2rem);border-radius:1rem}
label{display:block;font-weight:600;margin-bottom:.5rem}
textarea{box-sizing:border-box;width:100%;min-height:6rem;padding:.8rem;font:inherit;border:1px solid #879bb5;border-radius:.4rem}
button{margin-top:1rem;padding:.6rem 1rem;background:#174778;color:white;border:0;border-radius:.4rem;font:inherit}
button:disabled{opacity:.65}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#edf4fa;padding:1rem;border-radius:.4rem;font:inherit}
footer{margin-top:1.25rem;color:#405675;font-size:.875rem;line-height:1.5;text-align:center}
</style>
<main>
<h1>Asistente Académico</h1>
<p>Consulta indicadores y definiciones de un catálogo de demostración.</p>
<form id="f"><label for="q">Pregunta</label><textarea id="q" required minlength="3" maxlength="500"></textarea>
<button>Consultar</button></form><pre id="r" aria-live="polite" hidden></pre>
</main>
<footer>Versión 1.0.0 · Entrega final del curso Especialización IA para Roles Emergentes</footer>
<script>
const sesion = crypto.randomUUID();
const formulario = document.querySelector('#f');
const boton = formulario.querySelector('button');
const resultado = document.querySelector('#r');
formulario.onsubmit = async event => {
  event.preventDefault();
  boton.disabled = true;
  resultado.hidden = false;
  resultado.textContent = 'Consultando…';
  try {
    const respuesta = await fetch('/consulta', {method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({pregunta:document.querySelector('#q').value, session_id:sesion})});
    const dato = await respuesta.json();
    const traza = dato.trace_id ? '\\nTraza: ' + dato.trace_id : '';
    resultado.textContent = respuesta.ok
      ? dato.respuesta + '\\nFuentes: ' + (dato.fuentes.join(', ') || 'ninguna') +
        '\\nModo: ' + dato.modo + ' · Estado: ' + dato.estado + traza
      : (dato.mensaje || 'No se pudo completar la consulta.') + traza;
  } catch {
    resultado.textContent = 'No se pudo conectar con la interfaz.';
  } finally {
    boton.disabled = false;
  }
};
</script></html>"""


@app.post("/consulta")
async def consulta(request: Request):
    cuerpo = bytearray()
    async for bloque in request.stream():
        if len(cuerpo) + len(bloque) > 8192:
            return JSONResponse({"codigo": "cuerpo_excesivo", "mensaje": "La petición es demasiado grande."},
                                status_code=413)
        cuerpo.extend(bloque)
    try:
        async with httpx.AsyncClient(timeout=75, trust_env=False) as cliente:
            respuesta = await cliente.post(f"{API_URL}/consulta", content=bytes(cuerpo),
                                           headers={"Content-Type": "application/json"})
        contenido = respuesta.json()
    except (httpx.RequestError, ValueError):
        return JSONResponse({"codigo": "api_no_disponible", "mensaje": "La API no está disponible."},
                            status_code=502)
    return JSONResponse(contenido, status_code=respuesta.status_code)
