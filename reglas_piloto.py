from seguimiento_vocabulario import seguimiento_valido
"""Intenciones frecuentes del piloto; no contiene hechos sobre el DIF."""
import re
import unicodedata


def normalizar(texto):
    texto = unicodedata.normalize('NFD', texto.lower())
    texto = ''.join(c for c in texto if unicodedata.category(c) != 'Mn')
    return ' '.join(re.sub(r'[^\w\s]', ' ', texto).split())


def coincide(texto, patron):
    return bool(re.search(r'\b(?:' + patron + r')\b', texto))


def resultado(servicio='no_especificado', consulta='no_especificada',
              sede='no_especificada', transferencia=False, pregunta=''):
    return dict(servicio=servicio, consulta=consulta, sede=sede,
                solicita_transferencia=transferencia,
                requiere_aclaracion=bool(pregunta), pregunta=pregunta)


def clasificar_reglas(consulta, contexto):
    t = normalizar(consulta)
    t = re.sub(r'^(excelente|perfecto|muchas gracias|gracias|hola)\s+', '', t)
    servicios = []
    patrones = {
        'psicologia': r'psicologia|psicolog[oa]s?|atencion psicologica',
        'juridico': r'juridic[oa]|abogad[oa]s?|asesoria legal',
        'rehabilitacion_fisica': r'rehabilitacion fisica|terapia fisica|terapia ocupacional',
        'adicciones': r'adicciones|adiccion|alcoholismo'
    }
    for servicio, patron in patrones.items():
        if coincide(t, patron):
            servicios.append(servicio)
    sedes = [s for s in ['cris', 'uris', 'cria', 'santa_rita']
             if coincide(t, s.replace('_', ' '))]
    transferencia = coincide(
        t, r'transferir\w*|transfiere\w*|comuniqueme|comunicarme|'
        r'paseme|pasame|pasar(?:me)? con|hablar con (?:la |el |una |un )?'
        r'(?:persona|secretaria|recepcion|operador|representante|alguien)'
    ) or t in ['recepcion', 'secretaria', 'operador']
    if transferencia:
        return resultado(servicios[0] if len(servicios) == 1 else 'no_especificado',
                         sede=sedes[0] if len(sedes) == 1 else 'no_especificada',
                         transferencia=True)
    if len(servicios) > 1 or len(sedes) > 1:
        return resultado(pregunta='¿Qué servicio o sede quieres consultar primero?')

    consultas = []
    for accion, patron in {
        'contacto': r'telefono|telefonos|numero|contacto|extension',
        'horarios': r'horario|horarios|hora|horas|abren|cierran|atienden',
        'ubicacion': r'donde|direccion|ubicacion|como llegar',
        'requisitos': r'requisitos?|documentos?|papeles|documentacion|que necesito',
        'costos': r'cuesta|costo|costos|precio|precios|cuota|gratis',
        'descripcion': r'informacion|que ofrece|que servicios'
    }.items():
        if coincide(t, patron):
            consultas.append(accion)

    general = coincide(t, r'dif|oficina|oficinas|administrativo|administrativa|horario general')
    if not servicios and not sedes and not general and coincide(t, r'terapia|rehabilitacion'):
        accion = consultas[0] if len(consultas) == 1 else 'no_especificada'
        return resultado(consulta=accion,
                         pregunta='¿Buscas rehabilitación física o atención por adicciones?')

    if not servicios and not sedes and not general:
        # Only known short follow-ups inherit context. Unrelated questions go
        # to the optional interpreter instead of inheriting a random service.
        corta = re.sub(r'^(y |puedes |me puedes )', '', t)
        seguimiento = re.fullmatch(
            r'(?:cual es |cuales son |cuales |cual |que |donde |y )?'
            r'(?:su |sus |el |los |la |las )?'
            r'(?:telefono|telefonos|numero|horario|horarios|direccion|ubicacion|'
            r'requisitos|documentos|esta|cuesta)', corta
        )
        seguimiento = seguimiento or corta in [
            'que documentos necesito', 'que necesito',
            'puedes repetir ese numero nuevamente', 'repite',
            'repitelo', 'puedes repetirlo', 'donde esta', 'cuanto cuesta'
        ]
        seguimiento = seguimiento or seguimiento_valido(t, consultas)
        if not seguimiento:
            return None
        if coincide(t, r'repite|repetir|repitelo|repita') and not consultas:
            consultas = [contexto.get('consulta_anterior', 'no_especificada')]
        servicio = contexto.get('servicio', 'no_especificado')
        sede = contexto.get('sede', 'no_especificada')
    else:
        sede = sedes[0] if sedes else 'no_especificada'
        servicio = servicios[0] if servicios else (
            'general' if general else
            'rehabilitacion_fisica' if sede in ['cris', 'uris'] else 'adicciones'
        )
        if (sedes and not servicios and not general
                and contexto.get('sede') == sede
                and contexto.get('servicio') not in [None, 'no_especificado']):
            servicio = contexto['servicio']

    accion = consultas[0] if len(consultas) == 1 else (
        'varias' if consultas else 'no_especificada'
    )
    if accion == 'varias':
        return resultado(servicio, accion, sede,
                         pregunta='¿Qué dato necesitas primero: horario, teléfono, ubicación o requisitos?')
    if servicio == 'no_especificado' and sede == 'no_especificada':
        return resultado(consulta=accion, pregunta='¿Sobre qué servicio necesitas información?')
    return resultado(servicio, accion, sede)
