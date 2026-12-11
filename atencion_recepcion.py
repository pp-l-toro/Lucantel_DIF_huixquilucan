import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from conversar import responder as responder_catalogo

RUTA = Path(__file__).resolve().parent / "politica_atencion.json"

DIAS = [
    "lunes", "martes", "miercoles", "jueves",
    "viernes", "sabado", "domingo"
]

HORARIO_HABLADO = (
    "El horario general publicado es de lunes a jueves, "
    "de nueve de la mañana a cinco de la tarde, "
    "y los viernes de nueve de la mañana a tres de la tarde."
)


def cargar_politica():
    return json.loads(RUTA.read_text(encoding="utf-8"))


def estado_recepcion(ahora=None, config=None):
    config = config if config is not None else cargar_politica()
    zona = ZoneInfo(config["zona_horaria"])

    if ahora is None:
        ahora = datetime.now(zona)
    elif ahora.tzinfo is None:
        raise ValueError("La fecha de prueba debe incluir zona horaria.")
    else:
        ahora = ahora.astimezone(zona)

    fecha = ahora.date().isoformat()
    cierres = config["calendario"]["fechas_de_cierre"]

    if fecha in cierres:
        return False, "cierre"

    horario = config["recepcion"]["horario_semanal"].get(
        DIAS[ahora.weekday()]
    )

    if horario is None:
        return False, "fuera_de_horario"

    inicio, fin = horario
    hora = ahora.strftime("%H:%M")

    if inicio <= hora < fin:
        return True, "horario_publicado"

    return False, "fuera_de_horario"


def responder(resultado):
    if not resultado.get("solicita_transferencia"):
        return responder_catalogo(resultado)

    disponible, motivo = estado_recepcion()

    if motivo == "cierre":
        return (
            "Hoy hay un cierre registrado para la atención de recepción. "
            "Puedo seguir ayudándote con la información disponible.",
            None
        )

    if not disponible:
        return (
            "En este momento estamos fuera del horario general "
            "de atención de recepción. "
            + HORARIO_HABLADO
            + " Puedo seguir ayudándote con información.",
            None
        )

    return (
        "Estamos dentro del horario general publicado de atención. "
        "En este prototipo la conexión con recepción todavía "
        "está pendiente de configurar. "
        "Puedo seguir ayudándote con información.",
        None
    )
