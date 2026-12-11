import json
from pathlib import Path

from google import genai
from clasificador_local import clasificar

RUTA = Path(__file__).resolve().parent
CATALOGO = json.loads(
    (RUTA / "catalogo_piloto.json").read_text(encoding="utf-8")
)


def responder(resultado):
    if resultado["solicita_transferencia"]:
        return (
            "Has solicitado hablar con una persona. "
            "En este prototipo la transferencia todavía no está conectada.",
            None
        )

    if resultado["requiere_aclaracion"]:
        return resultado["pregunta"], None

    servicio = resultado["servicio"]
    consulta = resultado["consulta"]
    sede = resultado["sede"]

    if sede != "no_especificada":
        ficha = CATALOGO.get(sede)
        if ficha is None:
            return (
                "Todavía no tengo cargados los datos de esa sede "
                "en el catálogo del piloto.",
                None
            )

        if consulta in ("contacto", "horarios", "ubicacion"):
            texto = ficha.get(consulta)
            if texto:
                return texto, ficha["fuente"]

        return (
            "Todavía no tengo cargada esa información para "
            + ficha["nombre"]
            + ". Puedo proporcionarte su teléfono, horario o ubicación.",
            None
        )

    if servicio == "rehabilitacion_fisica":
        return (
            "¿Buscas información del CRIS en San Juan Bautista "
            "o de la URIS en San Fernando?",
            None
        )

    ficha = CATALOGO.get(servicio)
    if ficha is None:
        return (
            "Esa información todavía no está cargada en el piloto. "
            "Puedo orientarte sobre contactos de psicología y jurídico, "
            "o sobre teléfonos, horarios y ubicación del CRIS y la URIS.",
            None
        )

    texto = ficha.get(consulta)
    if texto:
        return texto, ficha["fuente"]

    if consulta == "no_especificada":
        return (
            "¿Qué necesitas saber sobre "
            + ficha["nombre"]
            + ": requisitos, horarios, ubicación, costos o contacto?",
            None
        )

    if consulta == "costos":
        return (
            "No tengo confirmada la cuota de " + ficha["nombre"] + ". "
            + ficha.get("contacto", "Puedes consultar directamente con el área."),
            None
        )

    return (
        "Todavía no tengo cargada esa información para "
        + ficha["nombre"]
        + ". Por ahora puedo proporcionarte su teléfono.",
        None
    )


def main():
    client = genai.Client(http_options={"timeout": 20000})
    contexto = {}

    print("Asistente DIF — piloto por texto")
    print("Escribe nueva para reiniciar o salir para terminar.")

    while True:
        consulta = input("\nPersona: ").strip()

        if consulta.lower() == "salir":
            break

        if consulta.lower() == "nueva":
            contexto = {}
            print("Conversación reiniciada.")
            continue

        if not consulta:
            continue

        try:
            resultado = clasificar(client, consulta, contexto)

            if (
                contexto.get("esperando_sede")
                and resultado["sede"] in ("cris", "uris")
                and resultado["servicio"] in (
                    "rehabilitacion_fisica", "no_especificado"
                )
                and resultado["consulta"] == "no_especificada"
                and not resultado["solicita_transferencia"]
            ):
                resultado["servicio"] = "rehabilitacion_fisica"
                resultado["consulta"] = contexto["consulta_anterior"]
                resultado["requiere_aclaracion"] = False
                resultado["pregunta"] = ""

            texto, fuente = responder(resultado)

        except Exception as error:
            print("DIAGNÓSTICO:", type(error).__name__, str(error))
            print("Asistente: No pude procesar la consulta. Intenta nuevamente.")
            continue

        print("Asistente:", texto)
        if fuente:
            print("Fuente para revisión:", fuente)

        contexto = {
            "servicio": resultado["servicio"],
            "sede": resultado["sede"],
            "consulta_anterior": resultado["consulta"],
            "pregunta_pendiente": texto,
            "esperando_sede": (
                resultado["servicio"] == "rehabilitacion_fisica"
                and resultado["sede"] == "no_especificada"
                and not resultado["requiere_aclaracion"]
                and not resultado["solicita_transferencia"]
            )
        }


if __name__ == "__main__":
    main()
