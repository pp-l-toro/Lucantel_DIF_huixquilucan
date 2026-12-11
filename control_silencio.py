from time import monotonic
from dialogo_social import respuesta_social

INTENTOS = {}


def respuesta_de_control(texto, llamada):
    ahora = monotonic()

    for clave, datos in list(INTENTOS.items()):
        if ahora - datos["actividad"] > 600:
            del INTENTOS[clave]

    if texto.strip():
        INTENTOS.pop(llamada, None)
        return respuesta_social(texto)

    anteriores = INTENTOS.get(llamada, {}).get("cantidad", 0)
    cantidad = anteriores + 1

    INTENTOS[llamada] = {
        "cantidad": cantidad,
        "actividad": ahora
    }

    if cantidad == 1:
        return (
            "No alcancé a escuchar tu pregunta. "
            "Después del tono, puedes hablar con calma. "
            "Si terminaste, puedes colgar.",
            False
        )

    INTENTOS.pop(llamada, None)
    return (
        "Como no recibí otra pregunta, voy a terminar la llamada. "
        "Puedes volver a comunicarte cuando lo necesites. "
        "Que tengas un buen día.",
        True
    )
