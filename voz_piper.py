import hashlib
import re
import shutil
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
PYTHON_PIPER = BASE / ".venv-piper/bin/python"
MODELO = BASE / "voces/es_MX-claude-high.onnx"
CACHE_DIR = BASE / "cache_tts"
CACHE_DIR.mkdir(exist_ok=True)

DIGITOS = {
    "0": "cero", "1": "uno", "2": "dos", "3": "tres",
    "4": "cuatro", "5": "cinco", "6": "seis",
    "7": "siete", "8": "ocho", "9": "nueve"
}


def preparar_texto(texto):
    texto = re.sub(r"\bDIF\b", "dif", texto)

    def telefono(coincidencia):
        grupos = coincidencia.group().split()
        return ". ".join(
            ", ".join(DIGITOS[d] for d in grupo)
            for grupo in grupos
        )

    return re.sub(r"\b\d{2} \d{4} \d{4}\b", telefono, texto)


def generar_voz_piper(texto, destino):
    if not PYTHON_PIPER.is_file() or not MODELO.is_file():
        raise RuntimeError("Falta el entorno Piper o el modelo mexicano.")

    texto_limpio = preparar_texto(texto)
    clave_hash = hashlib.md5(texto_limpio.encode("utf-8")).hexdigest()
    archivo_cache = CACHE_DIR / f"{clave_hash}.wav"

    if archivo_cache.is_file() and archivo_cache.stat().st_size > 100:
        shutil.copyfile(archivo_cache, destino)
        return

    subprocess.run(
        [
            str(PYTHON_PIPER), "-m", "piper_tts",
            "-m", str(MODELO),
            "-f", str(archivo_cache),
            "--", texto_limpio
        ],
        check=True,
        timeout=60,
        stdout=subprocess.DEVNULL
    )
    shutil.copyfile(archivo_cache, destino)
