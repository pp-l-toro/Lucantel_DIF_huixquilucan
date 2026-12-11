from pathlib import Path

from google import genai
from clasificador_local import clasificar
from conversar import responder

CARPETA = Path(__file__).resolve().parent
ARCHIVO = CARPETA / "transcripcion.txt"

if not ARCHIVO.is_file():
    raise SystemExit("Primero ejecuta transcribir.py.")

texto = ARCHIVO.read_text(encoding="utf-8").strip()

if not texto:
    raise SystemExit("La transcripción está vacía.")

print("Persona:", texto)

client = genai.Client(http_options={"timeout": 20000})

try:
    resultado = clasificar(client, texto, {})
    respuesta, fuente = responder(resultado)
except Exception as error:
    print("DIAGNÓSTICO:", type(error).__name__, str(error))
    raise SystemExit("No pude generar la respuesta. Intenta nuevamente.")

print("Asistente:", respuesta)

if fuente:
    print("Fuente para revisión:", fuente)

(CARPETA / "respuesta.txt").write_text(respuesta, encoding="utf-8")
