import re
import unicodedata

from gemini_opcional import clasificar_gemini
from reglas_piloto import clasificar_reglas


def normalizar(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(
        letra for letra in texto
        if unicodedata.category(letra) != "Mn"
    )
    texto = "".join(
        letra if letra.isalnum() or letra.isspace() else " "
        for letra in texto
    )
    return " ".join(texto.split())


PATRONES_CONSULTA = {
    "ubicacion": r"\b(donde esta|direccion|ubicacion|como llego|como llegar|donde queda)\b",
    "contacto": r"\b(telefono|numero|contacto|extension|donde marco|a que numero)\b",
    "horarios": r"\b(horario|horarios|a que hora|que hora abre|que hora cierra|cuando atienden|suorario)\b",
    "requisitos": r"\b(requisito|requisitos|documento|documentos|papeles|documentacion|que necesito|que piden|que llevo|que debo llevar)\b",
    "costos": r"\b(costo|costos|cuota|cuotas|precio|precios|cuanto cuesta|cuanto cobran|es gratis|tiene costo)\b",
}

PATRONES_SERVICIO = {
    "psicologia": r"\b(psicologia|psicologico|psicologica|terapia|salud mental)\b",
    "juridico": r"\b(juridico|juridica|abogado|abogada|asesoria legal|legal)\b",
}

PATRONES_SEDE = {
    "cris": r"\b(cris)\b",
    "uris": r"\b(uris)\b",
}


def _detectar_consulta(texto):
    for tipo, patron in PATRONES_CONSULTA.items():
        if re.search(patron, texto):
            return tipo
    return None


def _detectar_servicio(texto):
    for servicio, patron in PATRONES_SERVICIO.items():
        if re.search(patron, texto):
            return servicio
    return None


def _detectar_sede(texto):
    for sede, patron in PATRONES_SEDE.items():
        if re.search(patron, texto):
            return sede
    return None


def clasificar(client, consulta, contexto):
    local = clasificar_reglas(consulta, contexto)
    if local is not None:
        print("[Intención local: sin consultar Gemini]", flush=True)
        return local

    texto = normalizar(consulta)
    consulta_detectada = _detectar_consulta(texto)
    servicio_detectado = _detectar_servicio(texto)
    sede_detectada = _detectar_sede(texto)

    # 1. Si menciona un servicio explícito + una intención (ej. "telefono de psicologia", "costo de terapia")
    if servicio_detectado and consulta_detectada:
        print(f"[Servicio+Consulta local: {servicio_detectado}/{consulta_detectada}]", flush=True)
        return {
            "servicio": servicio_detectado,
            "consulta": consulta_detectada,
            "sede": sede_detectada or contexto.get("sede", "no_especificada"),
            "solicita_transferencia": False,
            "requiere_aclaracion": False,
            "pregunta": ""
        }

    # 2. Si menciona una sede explícita (CRIS o URIS) + una intención
    if sede_detectada and consulta_detectada:
        print(f"[Sede+Consulta local: {sede_detectada}/{consulta_detectada}]", flush=True)
        return {
            "servicio": servicio_detectado or "general",
            "consulta": consulta_detectada,
            "sede": sede_detectada,
            "solicita_transferencia": False,
            "requiere_aclaracion": False,
            "pregunta": ""
        }

    # 3. Seguimiento usando el servicio o sede guardados en memoria de la llamada
    servicio_ctx = contexto.get("servicio", "no_especificado")
    sede_ctx = contexto.get("sede", "no_especificada")
    tiene_contexto = (
        sede_ctx in ("cris", "uris")
        or servicio_ctx in ("psicologia", "juridico")
    )

    if tiene_contexto and consulta_detectada and not contexto.get("esperando_sede"):
        print(f"[Seguimiento contextual local: {servicio_ctx}/{consulta_detectada}]", flush=True)
        return {
            "servicio": servicio_ctx,
            "consulta": consulta_detectada,
            "sede": sede_ctx,
            "solicita_transferencia": False,
            "requiere_aclaracion": False,
            "pregunta": ""
        }

    return clasificar_gemini(client, consulta, contexto)
