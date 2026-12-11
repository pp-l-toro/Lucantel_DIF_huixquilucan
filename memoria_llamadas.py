import re
import unicodedata
from time import monotonic

from clasificador_local import clasificar

SESIONES = {}

SEGUIMIENTOS = {
    "contacto": {
        "cual es su telefono", "y cual es su telefono",
        "su telefono", "y su telefono", "el telefono",
        "telefono", "contacto"
    },
    "horarios": {
        "cual es su horario", "y cual es su horario",
        "su horario", "y su horario", "horario", "horarios"
    },
    "ubicacion": {
        "donde esta", "y donde esta",
        "cual es su direccion", "ubicacion"
    },
    "requisitos": {
        "requisitos", "los requisitos", "y los requisitos",
        "que documentos necesito", "que documentos llevo"
    },
    "costos": {
        "cuanto cuesta", "y cuanto cuesta", "costo", "costos"
    }
}


def normalizar(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(
        c for c in texto if unicodedata.category(c) != "Mn"
    )
    texto = re.sub(r"[^\w\s]", " ", texto)
    texto = " ".join(texto.split())
    return re.sub(
        r"^(?:excelente|perfecto|gracias|muy bien)\s+", "", texto
    )


def clasificar_con_memoria(client, texto, llamada):
    ahora = monotonic()

    for clave, sesion in list(SESIONES.items()):
        if ahora - sesion["actividad"] > 600:
            del SESIONES[clave]

    contexto = SESIONES.get(llamada, {}).get("contexto", {})
    frase = normalizar(texto)
    resultado = None

    # Seguimiento flexible de horario.
    frase_horario = re.sub(r"\borario\b", "horario", frase)
    frase_horario = re.sub(r"\bsuorario\b", "su horario", frase_horario)

    horario_seguimiento = re.fullmatch(
        r"(?:y )?"
        r"(?:(?:cual|cuando) es |cuales son |cuales |que )?"
        r"(?:su |sus |el |los )?horarios?",
        frase_horario
    )

    tiene_tema = (
        contexto.get("servicio") not in (None, "no_especificado", "otro")
        or contexto.get("sede") in ("cris", "uris", "cria", "santa_rita")
    )

    if horario_seguimiento and tiene_tema:
        resultado = {
            "servicio": contexto.get("servicio", "no_especificado"),
            "consulta": "horarios",
            "sede": contexto.get("sede", "no_especificada"),
            "solicita_transferencia": False,
            "requiere_aclaracion": False,
            "pregunta": ""
        }
        print("Seguimiento local: horarios", flush=True)

    # Peticiones flexibles para repetir el último dato.
    es_repeticion = bool(re.search(
        r"\b(repite\w*|repita\w*|repetir\w*|otra vez)\b",
        frase
    )) and not re.search(
        r"\b(telefono|numero|horario|direccion|ubicacion|requisito\w*|documento\w*|costo\w*|cuota)\b",
        frase
    )

    if resultado is None and es_repeticion:
        anterior = contexto.get("consulta_anterior")
        if anterior in (
            "contacto", "horarios", "ubicacion",
            "requisitos", "costos", "descripcion"
        ) and (
            contexto.get("servicio") not in (
                None, "no_especificado", "otro"
            )
            or contexto.get("sede") in (
                "cris", "uris", "cria", "santa_rita"
            )
        ):
            resultado = {
                "servicio": contexto.get("servicio", "no_especificado"),
                "consulta": anterior,
                "sede": contexto.get("sede", "no_especificada"),
                "solicita_transferencia": False,
                "requiere_aclaracion": False,
                "pregunta": ""
            }
            print("Repetición local:", anterior, flush=True)

    # Seguimientos sobre documentos y cuotas del tema actual.
    seguimiento_adicional = None

    if re.fullmatch(
        r"(?:y )?"
        r"(?:(?:que|quiero|cuales|cuales son) )?"
        r"(?:documentos|papeles|requisitos)"
        r"(?: (?:necesito|llevo|piden|se necesitan))?"
        r"(?: por favor)?",
        frase
    ):
        seguimiento_adicional = "requisitos"

    elif re.fullmatch(
        r"(?:y )?"
        r"(?:(?:cual es|cuanto es|cuanto cuesta) )?"
        r"(?:la |el )?"
        r"(?:cuota(?: de)? recuperacion|cuota|costo|precio)"
        r"(?: cuanto dinero es eso| cuanto es| por favor)?",
        frase
    ) or frase in {
        "cuanto dinero es eso",
        "cuanto tengo que pagar",
        "y cuanto tengo que pagar",
        "cuanto se paga",
        "y cuanto se paga",
    }:
        seguimiento_adicional = "costos"

    if resultado is None and seguimiento_adicional and (
        contexto.get("servicio") not in (
            None, "no_especificado", "otro"
        )
        or contexto.get("sede") in (
            "cris", "uris", "cria", "santa_rita"
        )
    ):
        resultado = {
            "servicio": contexto.get("servicio", "no_especificado"),
            "consulta": seguimiento_adicional,
            "sede": contexto.get("sede", "no_especificada"),
            "solicita_transferencia": False,
            "requiere_aclaracion": False,
            "pregunta": ""
        }
        print("Seguimiento local:", seguimiento_adicional, flush=True)

    # Preguntas cortas sobre el servicio ya identificado.
    if contexto.get("servicio") not in (None, "no_especificado", "otro"):
        for consulta, frases in SEGUIMIENTOS.items():
            if frase in frases:
                resultado = {
                    "servicio": contexto["servicio"],
                    "consulta": consulta,
                    "sede": contexto.get("sede", "no_especificada"),
                    "solicita_transferencia": False,
                    "requiere_aclaracion": False,
                    "pregunta": ""
                }
                print("Seguimiento local:", consulta, flush=True)
                break

    if resultado is None:
        resultado = clasificar(client, texto, contexto)

    # Si preguntamos por un servicio o sede y el usuario lo elige,
    # conservamos el dato que había solicitado.
    pendiente = contexto.get("consulta_pendiente")
    if (
        pendiente
        and resultado["consulta"] == "no_especificada"
        and (
            resultado["servicio"] not in ("no_especificado", "otro")
            or resultado["sede"] != "no_especificada"
        )
        and not resultado["solicita_transferencia"]
    ):
        resultado["consulta"] = pendiente
        resultado["requiere_aclaracion"] = False
        resultado["pregunta"] = ""

    consulta_pendiente = None
    if (
        resultado["consulta"] not in ("no_especificada", "varias")
        and (
            resultado["requiere_aclaracion"]
            or (
                resultado["servicio"] == "rehabilitacion_fisica"
                and resultado["sede"] == "no_especificada"
            )
        )
    ):
        consulta_pendiente = resultado["consulta"]

    # Una aclaración sin tema identificado no borra la memoria.
    conservar_contexto = (
        resultado["requiere_aclaracion"]
        and resultado["servicio"] == "no_especificado"
        and resultado["sede"] == "no_especificada"
        and not resultado["solicita_transferencia"]
    )

    SESIONES[llamada] = {
        "actividad": ahora,
        "contexto": {
            "servicio": resultado["servicio"],
            "sede": resultado["sede"],
            "consulta_anterior": resultado["consulta"],
            "consulta_pendiente": consulta_pendiente,
            "pregunta_pendiente": resultado["pregunta"]
        }
    }

    if conservar_contexto:
        guardado = SESIONES[llamada]["contexto"]
        for campo in (
            "servicio", "sede", "consulta_anterior", "consulta_pendiente"
        ):
            if campo in contexto:
                guardado[campo] = contexto[campo]

    print("CONTEXTO:", SESIONES[llamada]["contexto"], flush=True)
    return resultado
