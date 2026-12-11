"""Reconoce seguimientos por palabras clave de intención cuando ya hay contexto."""
import unicodedata


def _normalizar(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


CLAVES_SEGUIMIENTO = {
    "telefono", "telefonos", "numero", "numeros", "contacto", "extension", "llamar",
    "horario", "horarios", "hora", "horas", "abre", "abren", "cierra", "cierran", "atienden", "atiende",
    "donde", "direccion", "ubicacion", "llegar", "encuentra", "queda",
    "requisito", "requisitos", "documento", "documentos", "papeles", "documentacion", "llevar", "piden",
    "cuesta", "cuestan", "costo", "costos", "precio", "precios", "cuota", "cuotas", "recuperacion", "gratis", "pagar", "pago"
}


def seguimiento_valido(texto, consultas):
    if not consultas:
        return False
    palabras = set(_normalizar(texto).split())
    return bool(palabras & CLAVES_SEGUIMIENTO)
