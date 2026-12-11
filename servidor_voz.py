import os
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from control_silencio import respuesta_de_control
from dialogo_social import respuesta_social
from memoria_llamadas import clasificar_con_memoria
from voz_piper import generar_voz_piper
import re
import socketserver
import subprocess
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

from clasificador_local import clasificar
from atencion_recepcion import responder

BASE = Path(__file__).resolve().parent
ULTIMAS_RESPUESTAS = {}
AUDIOS = Path("/var/lib/asterisk/sounds/custom/dif-llamadas")

print("Cargando reconocimiento de voz...", flush=True)
modelo = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8",
    cpu_threads=2,
    download_root=str(BASE / "modelos")
)

client = None  # Gemini es opcional; no se crea un cliente obligatorio.


def ejecutar(argumentos):
    subprocess.run(
        argumentos, check=True, timeout=30,
        stdout=subprocess.DEVNULL
    )


def transcribir(entrada, convertido):
    ejecutar([
        "sox", str(entrada),
        "-r", "16000", "-c", "1", "-b", "16",
        "-e", "signed-integer", str(convertido)
    ])

    with wave.open(str(convertido), "rb") as archivo:
        audio = np.frombuffer(
            archivo.readframes(archivo.getnframes()),
            dtype="<i2"
        ).astype(np.float32) / 32768.0

    segmentos, _ = modelo.transcribe(
        audio, language="es", beam_size=5,
        vad_filter=True, condition_on_previous_text=False,
        initial_prompt="DIF Huixquilucan, psicología, jurídico, CRIS, URIS, documentos, requisitos, cuota de recuperación, horarios, ubicación, cita."
    )
    return " ".join(s.text.strip() for s in segmentos).strip()


class Llamada(socketserver.StreamRequestHandler):
    def handle(self):
        entorno = {}
        while True:
            linea = self.rfile.readline().decode("utf-8").strip()
            if not linea:
                break
            clave, _, valor = linea.partition(":")
            entorno[clave] = valor.strip()

        identificador = entorno.get("agi_arg_1", "")
        if not re.fullmatch(r"[0-9.]+", identificador):
            print("Identificador inválido", flush=True)
            return

        turno = entorno.get("agi_arg_2", "")
        estado = entorno.get("agi_arg_3", "")
        if not re.fullmatch(r"[0-9]+", turno):
            print("Turno inválido:", turno, flush=True)
            return

        entrada = AUDIOS / f"{identificador}-{turno}.wav"
        print(
            "LLAMADA:", identificador,
            "TURNO:", turno,
            "GRABACIÓN:", estado,
            flush=True
        )
        convertido = AUDIOS / f"{identificador}-16k.wav"
        temporal = AUDIOS / f"{identificador}-voz.wav"
        salida = AUDIOS / f"{identificador}-respuesta.wav"

        try:
            if not entrada.is_file():
                if estado == "SILENCE":
                    texto = ""
                else:
                    raise FileNotFoundError(
                        f"Falta grabación: {entrada}; estado={estado}"
                    )
            else:
                with wave.open(str(entrada), "rb") as grabacion:
                    tiene_audio = grabacion.getnframes() > 0
                texto = (
                    transcribir(entrada, convertido)
                    if tiene_audio else ""
                )
            print("Persona:", texto, flush=True)

            social, finalizar = respuesta_de_control(texto, identificador)
            if social:
                respuesta = social
            elif texto and re.search(r"\b(repite\w*|repita\w*|repetir\w*|otra vez)\b", texto.lower()) and not re.search(r"\b(tel[eé]fono|n[uú]mero|horario|direcci[oó]n|ubicaci[oó]n|requisito\w*|documento\w*|costo\w*|cuota)\b", texto.lower()) and identificador in ULTIMAS_RESPUESTAS:
                respuesta = ULTIMAS_RESPUESTAS[identificador]
                print("Repetición exacta de última respuesta", flush=True)
            elif texto:
                try:
                    resultado = clasificar_con_memoria(client, texto, identificador)
                    respuesta, _ = responder(resultado)
                except Exception as error:
                    print("Error de consulta:", error, flush=True)
                    respuesta = (
                        "No pude consultar la información en este momento. "
                        "Por favor intenta nuevamente."
                    )
            else:
                respuesta = (
                    "No pude reconocer tu pregunta. "
                    "Por favor llama nuevamente y habla después del tono."
                )

            print("Asistente:", respuesta, flush=True)
            if respuesta:
                ULTIMAS_RESPUESTAS[identificador] = respuesta

            # El texto se entrega por entrada estándar, sin usar un shell.
            generar_voz_piper(respuesta, temporal)
            ejecutar([
                "sox", "-v", "0.90", str(temporal),
                "-r", "8000", "-c", "1", "-b", "16",
                "-e", "signed-integer", str(salida)
            ])
            salida.chmod(0o640)

            comando = f'STREAM FILE "{salida.with_suffix("")}" ""\n'
            self.wfile.write(comando.encode("utf-8"))
            self.wfile.flush()
            resultado_agi = self.rfile.readline().decode("utf-8").strip()
            print("Reproducción:", resultado_agi, flush=True)

            if (
                not resultado_agi
                or resultado_agi == "HANGUP"
                or resultado_agi.startswith("200 result=-1")
            ):
                print("Canal finalizado:", identificador, flush=True)
                return

            if finalizar:
                self.wfile.write(b"HANGUP\n")
                self.wfile.flush()
                self.rfile.readline()


        except Exception as error:
            print(
                "Error de llamada:", identificador,
                type(error).__name__, error, flush=True
            )
            try:
                self.wfile.write(b"SET VARIABLE DIF_ERROR 1\n")
                self.wfile.flush()
                self.rfile.readline()
            except OSError:
                pass


class Servidor(socketserver.TCPServer):
    allow_reuse_address = True


if __name__ == "__main__":
    with Servidor(("127.0.0.1", 4573), Llamada) as servidor:
        print("Servidor listo en 127.0.0.1:4573", flush=True)
        print("Déjalo abierto. Para detenerlo: Ctrl+C.", flush=True)
        servidor.serve_forever()
