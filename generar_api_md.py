"""Genera la referencia Markdown a partir de OpenAPI y peticiones ASGI."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from casos import CASOS
from api.main import app

DESTINO = Path("docs/api.md")
EJEMPLOS = {
    ("get", "/salud"): ("V-01",),
    ("post", "/consulta"): ("V-02", "V-05", "I-01"),
    ("get", "/indicadores/{nombre}"): ("V-03", "I-06", "I-05"),
    ("get", "/fuentes/{fuente_id}"): ("V-04", "I-09", "I-10"),
}


def resolver(openapi, esquema):
    referencia = esquema.get("$ref")
    return openapi["components"]["schemas"][referencia.rsplit("/", 1)[-1]] if referencia else esquema


def parametros(openapi, operacion):
    for parametro in operacion.get("parameters", ()):
        esquema = resolver(openapi, parametro["schema"])
        yield parametro["name"], parametro["in"], parametro["required"], esquema
    cuerpo = operacion.get("requestBody")
    if cuerpo:
        esquema = resolver(openapi, cuerpo["content"]["application/json"]["schema"])
        for nombre, campo in esquema["properties"].items():
            yield nombre, "JSON", nombre in esquema.get("required", ()), resolver(openapi, campo)


def reglas(esquema):
    valor = next((parte for parte in esquema.get("anyOf", ()) if parte.get("type") != "null"), esquema)
    detalles = [f"tipo `{valor['type']}`"] if "type" in valor else []
    for clave, etiqueta in (("minLength", "longitud mínima"), ("maxLength", "longitud máxima"),
                           ("minimum", "mínimo"), ("maximum", "máximo"), ("pattern", "patrón")):
        if clave in valor:
            detalles.append(f"{etiqueta} `{valor[clave]}`")
    if "default" in esquema:
        detalles.append(f"valor por omisión `{esquema['default']}`")
    if esquema.get("description"):
        detalles.append(esquema["description"])
    return ", ".join(detalles)


def ejemplo(cliente, metodo, ruta, estado, cuerpo=None, titulo=None):
    respuesta = cliente.request(metodo, ruta, json=cuerpo)
    if respuesta.status_code != estado:
        raise ValueError(f"{metodo} {ruta}: se esperaba HTTP {estado} y se recibió {respuesta.status_code}")
    peticion = [f"```http", f"{metodo} {ruta}"]
    if cuerpo is not None:
        peticion += ["Content-Type: application/json", "", json.dumps(cuerpo, ensure_ascii=False)]
    datos = respuesta.json()
    if datos.get("trace_id"):
        datos["trace_id"] = "<id-generado>"
    return [
        f"### {titulo} (HTTP {estado})", "", *peticion, "```", "", "```json",
        json.dumps(datos, ensure_ascii=False, indent=2), "```", "",
    ]


def generar():
    casos = {caso["id"]: caso for caso in CASOS}
    with TemporaryDirectory(prefix="api-referencia-") as temporal, patch.dict("os.environ", {
        "SERVICIO_MODO": "local", "GEMINI_API_KEY": "",
        "RUTA_REGISTRO": str(Path(temporal) / "consultas.jsonl"),
    }):
        with TestClient(app, raise_server_exceptions=False) as cliente:
            openapi = cliente.get("/openapi.json").raise_for_status().json()
            operaciones = {(metodo, ruta) for ruta, metodos in openapi["paths"].items() for metodo in metodos}
            if operaciones != EJEMPLOS.keys():
                raise ValueError("Las operaciones de OpenAPI y la selección de ejemplos no coinciden.")
            lineas = [
                "# Referencia de la API", "",
                "<!-- Generado por generar_api_md.py. -->", "",
                "API académica de demostración. Los ejemplos se ejecutan en memoria en modo local.",
                "El marcador `<id-generado>` representa una traza distinta en cada consulta.",
                "Con el servicio activo, Swagger está en `/docs` y el contrato en `/openapi.json`.", "",
                "Un error devuelve `codigo` y `mensaje`. El error 422 incluye `campos`.",
                "Una pregunta válida sin evidencia devuelve HTTP 200 y `sin_evidencia`.", "",
            ]
            for (metodo, ruta), ids in EJEMPLOS.items():
                operacion = openapi["paths"][ruta][metodo]
                lineas += [f"## {metodo.upper()} {ruta}", "", operacion["summary"] + ".", ""]
                campos = list(parametros(openapi, operacion))
                if campos:
                    lineas += [
                        f"- `{nombre}` ({lugar}, {'obligatorio' if requerido else 'opcional'}). {reglas(esquema)}"
                        for nombre, lugar, requerido, esquema in campos
                    ] + [""]
                else:
                    lineas += ["Esta operación se llama sin parámetros ni cuerpo.", ""]
                lineas += ["| HTTP | Respuesta |", "| --- | --- |"]
                for codigo, datos in operacion["responses"].items():
                    esquema = datos.get("content", {}).get("application/json", {}).get("schema", {})
                    nombre = esquema.get("$ref", "").rsplit("/", 1)[-1]
                    modelo = f" — `{nombre}`" if nombre else ""
                    lineas.append(f"| {codigo} | {datos['description']}{modelo} |")
                lineas.append("")
                for id_ in ids:
                    caso = casos[id_]
                    lineas += ejemplo(cliente, caso["metodo"], caso["ruta"], caso["estado"],
                                      caso.get("json"), caso["descripcion"].capitalize())
                if ruta == "/consulta":
                    for defecto, estado, titulo in (
                        (RuntimeError("simulado"), 503, "Agente no disponible (fallo simulado)"),
                        (KeyError("simulado"), 500, "Error interno (fallo simulado)"),
                    ):
                        with patch("api.logica.consultar", side_effect=defecto):
                            lineas += ejemplo(cliente, "POST", ruta, estado, casos["V-02"]["json"], titulo)
            lineas += ["## Método no permitido", ""]
            lineas += ejemplo(cliente, "GET", "/consulta", 405, titulo="Método fuera del contrato")
    return "\n".join(lineas).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comprobar", action="store_true", help="Compara sin reescribir")
    args = parser.parse_args()
    texto = generar()
    if args.comprobar:
        vigente = DESTINO.is_file() and DESTINO.read_text(encoding="utf-8") == texto
        print("Referencia API vigente." if vigente else "Referencia API desactualizada. Ejecuta generar_api_md.py.")
        return vigente
    DESTINO.write_text(texto, encoding="utf-8")
    print(f"Referencia API generada en {DESTINO}.")
    return True


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
