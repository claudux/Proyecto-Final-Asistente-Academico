"""Comprueba las rutas HTTP y el recorrido local a través de la interfaz."""

import argparse

import httpx2

from casos import CASOS, ejecutar_caso


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--interfaz", default="http://127.0.0.1:8080")
    args = parser.parse_args()
    casos_web = [caso for caso in CASOS if caso["id"] in {"V-02", "V-05", "V-06", "I-01"}]
    try:
        with httpx2.Client(base_url=args.api, timeout=10, trust_env=False) as cliente:
            salud = cliente.get("/salud").raise_for_status().json()
            if salud.get("modo") != "local":
                print("FALLA: la comprobación reproducible requiere SERVICIO_MODO=local.")
                return False
            api = sum(ejecutar_caso(cliente, caso)[0] for caso in CASOS)
            openapi = cliente.get("/openapi.json").status_code == 200
        with httpx2.Client(base_url=args.interfaz, timeout=10, trust_env=False) as cliente:
            inicio = cliente.get("/")
            interfaz = inicio.status_code == 200 and "asistente académico" in inicio.text.casefold()
            flujo = sum(ejecutar_caso(cliente, caso)[0] for caso in casos_web)
    except (httpx2.HTTPError, ValueError) as error:
        print(f"FALLA: {type(error).__name__}. Comprueba los servicios, los puertos y el modo local.")
        return False
    print(f"API: {api} de {len(CASOS)} casos")
    print(f"Interfaz → API: {flujo} de {len(casos_web)} casos")
    print(f"OpenAPI disponible: {openapi}. Interfaz disponible: {interfaz}.")
    return api == len(CASOS) and flujo == len(casos_web) and openapi and interfaz


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
