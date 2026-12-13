"""Prepara, busca y consulta el índice documental."""

import argparse
import json

from .consulta import consultar, recuperar
from .indice import actualizar_indice, cargar_indice, indexar
from .seguridad import filtrar_documentos


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="accion", required=True)
    sub.add_parser("indexar", help="Crea embeddings reales e índice persistente")
    sub.add_parser("actualizar", help="Sincroniza cambios del corpus con el índice existente")
    consulta = sub.add_parser("consultar", help="Recupera y genera una respuesta con Gemini")
    consulta.add_argument("pregunta")
    consulta.add_argument("--k", type=int, default=2)
    busqueda = sub.add_parser("buscar", help="Muestra fragmentos del corpus ficticio sin llamar al modelo de chat")
    busqueda.add_argument("pregunta")
    busqueda.add_argument("--k", type=int, default=2)
    args = parser.parse_args()

    if args.accion == "indexar":
        resultado = indexar()
    elif args.accion == "actualizar":
        resultado = actualizar_indice()
    elif args.accion == "consultar":
        resultado = consultar(args.pregunta, args.k)
    else:
        documentos, tiempos = recuperar(cargar_indice(), args.pregunta, args.k)
        aceptados, descartados = filtrar_documentos(documentos)
        resultado = {
            "fragmentos": [{"id": doc.id, "fuente": doc.metadata["fuente"], "texto": doc.page_content}
                           for doc in aceptados],
            "descartados": descartados,
            "tiempos_ms": tiempos,
        }
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
