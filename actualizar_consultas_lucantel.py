"""Ejecutar con Python del entorno virtual desde ~/dif-bot. No usa internet."""
import ast
import json
import shutil
import sys
import types
from datetime import datetime
from pathlib import Path

AYUDA = '''"""Reconoce seguimientos por vocabulario; rechaza temas desconocidos."""
def seguimiento_valido(texto, consultas):
    if not consultas:
        return False
    permitidas = set("""
        y cual cuales que cuanto cuanta cuantos cuantas es son esta estan
        el la los las un una su sus de del para por favor me mi a al en
        necesito necesitamos llevo llevar traer tengo tenemos se piden pide
        solicitan solicita requieren requiere necesitan necesita quiero saber
        puede puedes podria podrias decir decirme dar darme explicame
        telefono telefonos numero numeros contacto extension
        horario horarios hora horas abre abren cierra cierran atienden atiende
        donde direccion ubicacion como llegar encuentra
        requisito requisitos documento documentos papeles documentacion
        cuesta cuestan costo costos precio precios cuota cuotas recuperacion
        gratis dinero pagar paga pago eso esto cual es
    """.split())
    return bool(texto.split()) and all(p in permitidas for p in texto.split())
'''


def cambiar(texto, antes, despues):
    if texto.count(antes) != 1:
        raise SystemExit('No encontré un bloque único esperado. No modifiqué nada: ' + antes[:90])
    return texto.replace(antes, despues, 1)


def main():
    base = Path.cwd()
    rutas = {n: base / n for n in ('reglas_piloto.py', 'conversar.py', 'catalogo_piloto.json')}
    if not all(p.is_file() for p in rutas.values()):
        raise SystemExit('Ejecuta este archivo desde ~/dif-bot con el entorno virtual activado.')
    originales = {n: p.read_text(encoding='utf-8') for n, p in rutas.items()}
    reglas = originales['reglas_piloto.py']
    if 'from seguimiento_vocabulario import seguimiento_valido' in reglas:
        raise SystemExit('Este actualizador ya está instalado. No modifiqué nada.')
    helper = base / 'seguimiento_vocabulario.py'
    if helper.exists():
        raise SystemExit('Ya existe seguimiento_vocabulario.py. No modifiqué nada.')
    reglas = 'from seguimiento_vocabulario import seguimiento_valido\n' + reglas
    reglas = cambiar(reglas, '        if not seguimiento:\n',
                     '        seguimiento = seguimiento or seguimiento_valido(t, consultas)\n        if not seguimiento:\n')
    reglas = cambiar(reglas,
        "general = coincide(t, r'oficina|oficinas|administrativo|administrativa|horario general|horario del dif')",
        "general = coincide(t, r'dif|oficina|oficinas|administrativo|administrativa|horario general')")

    conversacion = originales['conversar.py']
    antes = '''    return (
        "Todavía no tengo cargada esa información para "
        + ficha["nombre"]
        + ". Por ahora puedo proporcionarte su teléfono.",
        None
    )'''
    despues = '''    if consulta == "costos":
        return (
            "No tengo confirmada la cuota de " + ficha["nombre"] + ". "
            + ficha.get("contacto", "Puedes consultar directamente con el área."),
            None
        )

''' + antes
    conversacion = cambiar(conversacion, antes, despues)
    catalogo = json.loads(originales['catalogo_piloto.json'])
    general = catalogo.setdefault('general', {})
    if not isinstance(general, dict):
        raise SystemExit('La ficha general no tiene el formato esperado. No modifiqué nada.')
    general.update({
        'nombre': 'oficinas centrales del DIF',
        'horarios': 'El horario general del DIF es de lunes a jueves, de nueve de la mañana a cinco de la tarde, y los viernes de nueve de la mañana a tres de la tarde. Algunos servicios tienen horarios propios.',
        'contacto': 'El teléfono del conmutador del DIF es 55 8284 1740.',
        'ubicacion': 'Las oficinas centrales del DIF están en carretera Huixquilucan a San Ramón, número sesenta y seis, San Juan Bautista.',
        'fuente': 'https://portal.difhuixquilucan.gob.mx/contacto'
    })
    nuevos = {'reglas_piloto.py': reglas, 'conversar.py': conversacion,
              'catalogo_piloto.json': json.dumps(catalogo, ensure_ascii=False, indent=2) + '\n',
              'seguimiento_vocabulario.py': AYUDA}
    for nombre, contenido in nuevos.items():
        if nombre.endswith('.py'):
            ast.parse(contenido, filename=nombre)

    modulo = types.ModuleType('seguimiento_vocabulario')
    exec(AYUDA, modulo.__dict__)
    sys.modules['seguimiento_vocabulario'] = modulo
    espacio = {}
    exec(reglas, espacio)
    clasificar = espacio['clasificar_reglas']
    ctx = {'servicio': 'psicologia', 'sede': 'no_especificada', 'consulta_anterior': 'ubicacion'}
    pruebas = [
        ('¿Y qué documentos necesito?', 'psicologia', 'requisitos'),
        ('Quiero documentos necesito', 'psicologia', 'requisitos'),
        ('¿Y qué papeles necesito?', 'psicologia', 'requisitos'),
        ('¿Y cuál es la cuota de recuperación? ¿Cuál es el costo?', 'psicologia', 'costos'),
        ('¿Cuál es el horario del DIF Huixquilucan?', 'general', 'horarios'),
        ('Necesito saber el horario de oficina', 'general', 'horarios'),
        ('¿Dónde está el área de psicología?', 'psicologia', 'ubicacion'),
        ('¿Cuál es el teléfono de jurídico?', 'juridico', 'contacto'),
    ]
    for frase, servicio, consulta in pruebas:
        r = clasificar(frase, ctx)
        assert r and r['servicio'] == servicio and r['consulta'] == consulta and not r['requiere_aclaracion'], (frase, r)
    for frase in ('¿Qué documentos necesito para el pasaporte?', 'y quedo comento necesito', 'Necesito saber el horario del disc'):
        assert clasificar(frase, ctx) is None, frase
    r = clasificar('¿Y cuál es su teléfono y su horario?', ctx)
    assert r['requiere_aclaracion'] and r['consulta'] == 'varias', r
    r = clasificar('Quiero hablar con recepción', ctx)
    assert r['solicita_transferencia'], r
    r = clasificar('¿Qué documentos necesito?', {})
    assert r['requiere_aclaracion'] and r['servicio'] == 'no_especificado', r
    # Comprueba el resolver real, aislando solo dependencias externas.
    fake_google = types.ModuleType('google')
    fake_google.genai = types.SimpleNamespace()
    fake_local = types.ModuleType('clasificador_local')
    fake_local.clasificar = lambda *a: None
    previos = {n: sys.modules.get(n) for n in ('google', 'clasificador_local')}
    sys.modules['google'] = fake_google
    sys.modules['clasificador_local'] = fake_local
    try:
        arbol = ast.parse(conversacion)
        funcion = next(n for n in arbol.body if isinstance(n, ast.FunctionDef) and n.name == 'responder')
        resolver = {'CATALOGO': catalogo}
        exec(compile(ast.Module(body=[funcion], type_ignores=[]), '<resolver>', 'exec'), resolver)
        r = clasificar('¿Cuál es la cuota de psicología?', ctx)
        respuesta, fuente = resolver['responder'](r)
        if not catalogo['psicologia'].get('costos'):
            assert 'No tengo confirmada' in respuesta and fuente is None
        r = clasificar('¿Cuál es el horario del DIF?', ctx)
        respuesta, fuente = resolver['responder'](r)
        assert 'tres de la tarde' in respuesta and fuente == general['fuente']
    finally:
        for n, valor in previos.items():
            if valor is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = valor
    print('16 comprobaciones correctas: reglas, temas desconocidos y respuestas.')
    fecha = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    respaldo = base / ('respaldo-consultas-' + fecha)
    respaldo.mkdir()
    for nombre, ruta in rutas.items():
        shutil.copy2(ruta, respaldo / nombre)
    try:
        for nombre, contenido in nuevos.items():
            (base / nombre).write_text(contenido, encoding='utf-8')
    except Exception:
        for nombre, contenido in originales.items():
            (base / nombre).write_text(contenido, encoding='utf-8')
        if helper.exists():
            helper.unlink()
        raise
    print('Actualización instalada. Respaldo:', respaldo)
    print('No se modificaron Whisper, Piper, contraseñas, memoria ni Asterisk.')


if __name__ == '__main__':
    main()
