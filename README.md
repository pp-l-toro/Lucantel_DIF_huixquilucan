# LUCANTEL — Asistente Telefónico Conversacional con IA (DIF Huixquilucan)

> **Proyecto desarrollado por el Equipo 9 · HackathonIA UTEL (2026)**  
> **Video de demostración en vivo:** [Ver llamada real en YouTube](https://youtu.be/qh_YAGhPK0Q) (`https://youtu.be/qh_YAGhPK0Q`)

**LUCANTEL** (*Conectando territorios, cerrando brechas*) agrega inteligencia artificial conversacional sobre la infraestructura telefónica existente (conmutador Asterisk/SIP), permitiendo que cualquier ciudadano —sin necesidad de internet, smartphones ni aplicaciones— consulte en lenguaje natural requisitos, horarios, cuotas y ubicaciones oficiales del DIF Huixquilucan las 24 horas del día, los 7 días de la semana.

---

## Arquitectura del Sistema

* **Telefonía IP:** Asterisk 20 (PJSIP + FastAGI sobre TCP 127.0.0.1:4573)
* **STT (Voz a Texto):** SoX (8 -> 16 kHz) + faster-whisper (`base` + vocabulario institucional)
* **Comprensión y Memoria:** Clasificador determinista con memoria por llamada (`UNIQUEID`) y catálogo oficial JSON (*Zero-Hallucination*)
* **TTS (Texto a Voz):** Piper (`es_MX-claude-high`) con caché en disco por hash MD5 para respuestas en < 1 segundo

## Estructura del Repositorio

* `servidor_voz.py`: Servidor FastAGI que orquesta la recepción de llamadas, transcripción y síntesis de voz.
* `clasificador_local.py` / `reglas_piloto.py` / `seguimiento_vocabulario.py`: Motor de comprensión de intenciones en lenguaje natural.
* `memoria_llamadas.py`: Gestión de contexto conversacional por llamada para preguntas de seguimiento y repeticiones.
* `dialogo_social.py` / `control_silencio.py`: Manejo de saludos, despedidas y turnos vacíos.
* `voz_piper.py`: Síntesis de voz en español mexicano con normalización de números y caché MD5.
* `catalogo_piloto.json` / `politica_atencion.json`: Base de conocimiento oficial del DIF Huixquilucan.
* `asterisk/`: Plantillas sanitizadas de `extensions.conf` y `pjsip.conf`.

## Equipo 9 — HackathonIA UTEL
* Nora Aureny Allam González | Diana Lizeth Moreno Vazquez | Ana Cecilia Hernández Morales
* Jessica Venegas Mercado | Ezequiel Silvestre Silvar Garcia | Harold Ruben Silva Ruiz
* Omar Fabián Aguirre López | Ana Maria Villa Cano | Luz María Acosta Torres
* Gonzalo Ulises Bernal Ramírez | Saúl Ramírez Gutiérrez
