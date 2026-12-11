import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

CARPETA = Path(__file__).resolve().parent
AUDIO = CARPETA / "pregunta-16k.wav"

if not AUDIO.is_file():
    raise SystemExit("Falta convertir la grabación con SoX.")

with wave.open(str(AUDIO), "rb") as archivo:
    if (
        archivo.getnchannels() != 1
        or archivo.getframerate() != 16000
        or archivo.getsampwidth() != 2
        or archivo.getcomptype() != "NONE"
    ):
        raise SystemExit("Se requiere WAV PCM mono, 16 kHz y 16 bits.")

    muestras = np.frombuffer(
        archivo.readframes(archivo.getnframes()),
        dtype="<i2"
    ).astype(np.float32) / 32768.0

if muestras.size == 0:
    raise SystemExit("La grabación está vacía.")

print("Cargando el modelo...")

modelo = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8",
    cpu_threads=2,
    download_root=str(CARPETA / "modelos")
)

print("Transcribiendo la grabación en español...")

segmentos, _ = modelo.transcribe(
    muestras,
    language="es",
    beam_size=5,
    vad_filter=True,
    condition_on_previous_text=False
)

texto = " ".join(
    segmento.text.strip() for segmento in segmentos
).strip()

if texto:
    (CARPETA / "transcripcion.txt").write_text(texto, encoding="utf-8")
    print("\nTexto reconocido:", texto)
else:
    print("\nNo detecté voz. Prueba con una nueva grabación.")
