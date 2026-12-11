import re
import unicodedata


def respuesta_social(texto):
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = " ".join(re.sub(r"[^\w\s]", " ", t).split())

    # Aceptar cortesías antes de una despedida completa.
    t = re.sub(
        r"^(?:(?:ok|okay|bueno|perfecto|muy bien|"
        r"muchas gracias|gracias)\s+)+",
        "",
        t
    )

    # Filtrar ruidos o alucinaciones cortas de Whisper (ej. "no no no", "eh", "mm").
    palabras = t.split()
    if palabras and len(set(palabras)) == 1 and palabras[0] in {"no", "si", "eh", "ah", "mm", "mmm", "este", "bueno", "hola"}:
        return ("Te escucho. ¿En qué área del DIF puedo ayudarte?", False)

    # Primero atender dudas explícitas sobre recepción.
    consulta_recepcion = (
        "recepcion" in t
        and re.search(
            r"\b(cerrad[oa]|abiert[oa]|fuera de horario)\b", t
        )
    )

    if consulta_recepcion:
        from atencion_recepcion import estado_recepcion, HORARIO_HABLADO

        disponible, motivo = estado_recepcion()

        if motivo == "cierre":
            return (
                "Hoy hay un cierre registrado para recepción. "
                "El asistente puede seguir proporcionando información.",
                False
            )

        if not disponible:
            return (
                "Así es. Estamos fuera del horario general publicado "
                "de recepción. "
                + HORARIO_HABLADO
                + " Yo puedo seguir ayudándote con información.",
                False
            )

        return (
            "En este momento estamos dentro del horario general "
            "publicado de recepción. Eso no garantiza que "
            "un representante esté disponible.",
            False
        )

    # No colgar si la frase también contiene una consulta.
    contiene_consulta = re.search(
        r"\b(telefono|numero|horario|documentos|requisitos|"
        r"ubicacion|direccion|cuanto|donde|transferir|"
        r"transferirme|comunicarme)\b", t
    )

    # Reconocer expresiones completas de cierre de conversación.
    # Variantes completas observadas al despedirse.
    cierres_adicionales = {
        "no gracias o si esta bien",
        "no gracias asi esta bien",
        "no gracias esta bien",
        "no necesitan nada mas gracias",
        "no necesito nada mas gracias",
        "no necesito nada mas muchas gracias",
    }

    if t in cierres_adicionales:
        return (
            "Con gusto. Gracias por comunicarte con Lucantel. "
            "Que tengas un buen día. Hasta luego.",
            True
        )

    cierre_natural = re.fullmatch(
        r"(?:(?:no|bueno|perfecto|muy bien) )?"
        r"(?:(?:yo )?creo que )?"
        r"(?:asi esta bien|asista bien|esta bien asi|eso es todo|"
        r"seria todo|ya es todo|no necesito nada mas)"
        r"(?: (?:muchas )?gracias)?"
        r"(?: (?:hasta luego|adios|hasta pronto))?",
        t
    )

    if cierre_natural:
        return (
            "Con gusto. Gracias por comunicarte con Lucantel. "
            "Que tengas un buen día. Hasta luego.",
            True
        )

    despedida = (
        re.search(r"\b(hasta luego|adios|hasta pronto)$", t)
        or t in {
            "eso es todo", "eso es todo gracias",
            "no necesito nada mas", "terminar llamada",
            "no gracias", "no muchas gracias"
        }
    )

    if despedida and not contiene_consulta:
        return (
            "Con gusto. Gracias por comunicarte. "
            "Que tengas un buen día. Hasta luego.",
            True
        )

    agradecimiento = re.search(
        r"\b(gracias|te agradezco|se lo agradezco)$", t
    )

    if agradecimiento and not contiene_consulta:
        return (
            "Con gusto. ¿Necesitas algo más? "
            "Si terminaste, puedes decir hasta luego.",
            False
        )

    return None, False
