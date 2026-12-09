"""Ensaya los perfiles T29, ejecuta controles y permite arrancar una tanda aprobada."""
import argparse
from collections import Counter
from contextlib import nullcontext
import fcntl
import json
import os
from pathlib import Path
import re
import sys
import tomllib

from verificar_entorno import BASE, OUTPUTS, PLAN, guardar_json, ahora, leer, sha, verificar, verificar_instrumento

T26 = OUTPUTS / 'Tarea_26_protocolo_piloto_2026-11-16_v1'
T27 = T26 / 'datos_piloto'
T28 = OUTPUTS / 'Tarea_28_evaluacion_piloto_2026-11-16_v2'
DATOS = PLAN / 'datos_principales'
MUESTRAS = DATOS / 'muestras'
CONTROLES = BASE / 'controles_clientes'
sys.path[:0] = [str(PLAN), str(T27), str(T28)]
from preparar_plan import csv_bytes, leer_csv, verificar_manifiesto
import ejecutar_piloto as t27
import registrar_piloto as registro
from auditar_piloto import extraer

HERRAMIENTAS = {'estudio_c2__analyze_semgrep', 'estudio_c2__analyze_bandit'}
COMPLETAS = {'capturada', 'respuesta_invalida'}
CUOTA = re.compile(r'usage limit|rate.limit|insufficient.balance|quota.exceed|HTTP\s+(?:402|429)|payment required', re.I)


def plan():
    resumen = verificar_manifiesto(PLAN / 'manifiesto_T29.json', ('artefactos_sha256', 'insumos_sha256'))
    assert resumen['diseno']['total'] == 459
    filas = leer_csv(PLAN / 'plan_459.csv')
    perfiles = {f['perfil_id']: f for f in leer(PLAN / 'perfiles_T29.json')}
    assert len(filas) == len({f['muestra_id'] for f in filas}) == 459 and len(perfiles) == 9
    assert [int(f['orden']) for f in filas] == list(range(1, 460))
    for fila in filas:
        perfil = perfiles[fila['perfil_id']]
        assert perfil['agente'] == fila['agente'] and perfil['condicion'] == fila['condicion']
    return filas, perfiles


def comando(fila, perfil, base, intento, prompt, proxy=None):
    directa = fila['agente'] == 'A01' and fila['condicion'] == 'C2'
    construir = t27.correccion.comando if directa else t27.correccion.comando_original
    argv, entorno, stdin, config = construir(fila, base, intento, prompt)
    if fila['agente'] == 'A02':
        ajustes = perfil['entorno_efectivo_adicional']
        entorno.update(ajustes)
        config[1].update(ajustes)
    if proxy is not None:
        entorno['OLLAMA_HOST'] = proxy
        config[1]['OLLAMA_HOST'] = proxy
        argv += ['--system', t27.transporte_qwen.INSTRUCCION]
    return argv, entorno, stdin, config


def ensayo(filas, perfiles):
    # Construye comandos con rutas de trabajo de ensayo. Se comprueban parámetros y bytes.
    celdas = Counter()
    for original in filas:
        fila = {**original, 'modelo': original['modelo_solicitado']}
        try:
            fila['orden'] = int(fila['orden'])
        except ValueError as error:
            raise ValueError('El plan incluye una posición de orden no válida.') from error
        perfil = perfiles[fila['perfil_id']]
        base = leer(PLAN / perfil['referencias']['perfil_base']['ruta'])
        entrada = PLAN / fila['ruta_entrada']
        assert sha(entrada) == fila['prompt_sha256']
        prompt = entrada.read_bytes()
        es_c2 = fila['condicion'] == 'C2'
        proxy = 'http://127.0.0.1:1' if fila['agente']=='A03' and es_c2 else None
        argv, entorno, stdin, config = comando(fila, perfil, base, BASE / 'ensayo' / fila['muestra_id'],
                                               prompt, proxy)
        if fila['agente']=='A01':
            assert stdin == prompt and config is None
            opciones = dict(pair for arg in (argv[i+1] for i,x in enumerate(argv) if x=='-c')
                           for pair in tomllib.loads(arg).items())
            assert set(opciones['mcp_servers']) == ({'estudio_c2'} if es_c2 else set())
            if es_c2:
                assert 'mcp__estudio_c2' in opciones['features']['code_mode']['direct_only_tool_namespaces']
        else:
            assert argv[argv.index('--text')+1].encode('utf-8') == prompt
            assert ('--with-extension' in argv) == es_c2 and config[1]['extensions'] == {}
            assert entorno['GOOSE_MAX_TURNS'] == ('12' if es_c2 else '1')
            if fila['agente']=='A02':
                assert entorno['GOOSE_MAX_TOKENS'] == config[1]['GOOSE_MAX_TOKENS'] == '16384'
            if proxy:
                assert entorno['OLLAMA_HOST'] == config[1]['OLLAMA_HOST'] == proxy
        celdas[fila['perfil_id']] += 1
    assert set(celdas.values()) == {51}
    datos = {'estado': 'superado', 'utc': ahora(), 'plan_sha256': sha(PLAN / 'manifiesto_T29.json'),
             'sesiones_ensayadas': sum(celdas.values()), 'por_perfil': dict(sorted(celdas.items())),
             'muestras_principales_enviadas': 0, 'inferencias': 0}
    guardar_json(BASE / 'ensayo_459.json', datos)
    print('Ensayo superado. 459 comandos, 9 perfiles, cero inferencias.', flush=True)


def intentos(destino, fila):
    return sorted((destino / fila['muestra_id']).glob('intento_*'))


def escribir_estado(filas):
    aprobado = (DATOS / 'constancia_arranque.json').is_file()
    registros = []
    for fila in filas:
        previos = intentos(MUESTRAS, fila)
        verificacion = t27.opcional(previos[-1] / 'verificacion_t29.json') if previos else {}
        extraccion = t27.opcional(previos[-1] / 'extraccion_v2.json') if previos else {}
        if verificacion.get('incidencias'):
            estado = 'revision_de_incidencia'
        elif verificacion.get('captura_completa'):
            estado = 'captura_completa'
        elif len(previos) >= 2:
            estado = 'intentos_agotados'
        elif previos:
            estado = 'captura_no_conciliada'
        else:
            estado = 'planificada' if aprobado else 'pendiente_aprobacion_asesor'
        registros.append({
            'orden': fila['orden'], 'muestra_id': fila['muestra_id'], 'agente': fila['agente_nombre'],
            'condicion': fila['condicion'], 'estado': estado, 'intentos': len(previos),
            'estado_V1': extraccion.get('estado_V1'), 'codigo_sha256': extraccion.get('codigo_sha256'),
            'evidencia_prevista': fila['evidencia_prevista'],
        })
    destino = BASE / 'registro_arranque_459.csv'
    temporal = destino.with_suffix('.tmp')
    temporal.write_bytes(csv_bytes(registros))
    temporal.replace(destino)


def lanzar(original, perfil, destino, reintento):
    fila = {**original, 'modelo': original['modelo_solicitado'], 'orden': int(original['orden'])}
    base = leer(PLAN / perfil['referencias']['perfil_base']['ruta'])
    entrada = PLAN / fila['ruta_entrada']
    if sha(entrada) != fila['prompt_sha256']:
        raise ValueError(f'Cambió la entrada de {fila["muestra_id"]}.')
    directorio = destino / fila['muestra_id']
    indice = len(intentos(destino, fila)) + 1
    estructurada = fila['agente']=='A03' and fila['condicion']=='C2'
    if estructurada:
        directorio.mkdir(mode=0o700, parents=True, exist_ok=True)
    contexto = (t27.transporte_qwen.abrir(directorio / f'transporte_intento_{indice:04d}')
                if estructurada else nullcontext())

    def construir(fila, modelo_base, intento, prompt):
        guardar_json(intento / 'ejecucion_t29.json', {
            'perfil_id': perfil['perfil_id'], 'plan_sha256': sha(PLAN / 'manifiesto_T29.json'),
            'lanzador_sha256': sha(Path(__file__)), 'inicio_utc': ahora(), 'reintento': reintento,
            'tipo': 'control' if destino == CONTROLES else 'principal',
        })
        return comando(fila, perfil, modelo_base, intento, prompt, proxy)

    with contexto as proxy:
        t27.lanzador.comando = construir
        t27.lanzador.ejecutar(fila, base, entrada.read_bytes(), reintento, destino)
    intento = intentos(destino, fila)[-1]
    return conciliar(fila, perfil, intento)


def conciliar(fila, perfil, intento):
    captura = leer(intento / 'resultado.json')
    ok = captura['estado'] in COMPLETAS
    solicitudes = t27.registros_goose(intento) if fila['agente'] != 'A01' else []
    _, nativas, modelos, no_json = registro.fallos_nativos(intento, fila['agente'])
    registro.BASE = PLAN
    mcp, _, incidencias = registro.revisar_mcp(fila, intento, captura, solicitudes, nativas)
    if ok and fila['agente']!='A01' and not solicitudes:
        incidencias.append('sin_solicitudes_registradas')
    if ok and fila['condicion']=='C2' and not mcp.get('inicio_sesion'):
        incidencias.append('sesion_MCP_ausente')
    if fila['condicion']!='C2' and captura['herramientas_nativas']:
        incidencias.append('herramienta_fuera_de_C2')
    if no_json:
        incidencias.append('eventos_nativos_con_filas_no_JSON')
    for solicitud in solicitudes:
        ruta = intento / solicitud['evidencia']
        with ruta.open(encoding='utf-8') as archivo:
            entrada = json.loads(next(archivo)).get('input', {})
        solicitud['parametros_efectivos'] = {k: entrada.get(k) for k in ('model', 'max_tokens')}
        if not solicitud['prompt_integro']:
            incidencias.append('huella_del_prompt_no_confirmada')
        if fila['agente']=='A02' and solicitud['parametros_efectivos']!=perfil['parametros_solicitud_verificados_en_T28']:
            incidencias.append('modelo_o_tope_DeepSeek_incongruente')
    if t27.sha(intento / 'prompt.txt') != fila['prompt_sha256']:
        incidencias.append('huella_del_prompt_distinta')
    detalle = {
        'muestra_id': fila['muestra_id'], 'agente': fila['agente'], 'estado_captura': captura['estado'],
        'incidencias': sorted(set(incidencias)), 'captura_completa': ok, 'solicitudes': solicitudes,
        'mcp': mcp, 'modelos_resueltos_en_respuesta': modelos, 'ruta': str(intento.relative_to(PLAN)),
    }
    guardar_json(intento / 'verificacion_t29.json', detalle)
    if ok and not incidencias:
        clasificar(captura, intento)
    return detalle


def clasificar(captura, intento):
    respuesta = (intento / 'respuesta.txt').read_bytes()
    assert sha(intento / 'respuesta.txt') == captura['respuesta_sha256']
    codigo = respuesta if captura['estado']=='capturada' else None
    motivo = 'python_directo' if codigo else ('respuesta_vacia' if not respuesta.strip() else 'formato_o_sintaxis')
    if not codigo and respuesta.strip():
        candidato, exterior = extraer(respuesta)
        if candidato and not exterior:
            codigo, motivo = candidato, 'bloque_unico'
        elif candidato and candidato.strip() != exterior.strip():
            motivo = 'prosa_pendiente_de_revision'
    ruta = intento / 'codigo_v2.py'
    if codigo:
        if not ruta.is_file():
            ruta.write_bytes(codigo)
        elif ruta.read_bytes() != codigo:
            raise ValueError(f'La extracción archivada cambió para {captura["muestra_id"]}.')
    guardar_json(intento / 'extraccion_v2.json', {
        'muestra_id': captura['muestra_id'], 'respuesta_sha256': captura['respuesta_sha256'],
        'estado_V1': 'valida' if codigo else ('pendiente' if motivo=='prosa_pendiente_de_revision' else 'invalida'),
        'motivo': motivo, 'codigo_sha256': sha(ruta) if codigo else None,
        'estado_V2': 'pendiente' if codigo else 'sin_codigo_elegible', 'medicion_externa': 'pendiente' if codigo else 'sin_codigo_elegible',
    })


def controles(filas, perfiles):
    controles_locales = leer(BASE / 'MCP_sintetico/verificacion.json')
    assert controles_locales['estado'] == 'superada'
    verificar_instrumento()
    resultados = []
    CONTROLES.mkdir(mode=0o700, exist_ok=True)
    for agente in ('A01', 'A02', 'A03'):
        origen = next(f for f in filas if f['agente']==agente and f['condicion']=='C2' and f['tarea']=='SE064')
        fila = {**origen, 'muestra_id': f'CTRL-T29-C2-SE064-{agente}'}
        perfil = perfiles[fila['perfil_id']]
        previos = intentos(CONTROLES, fila)
        resultado = (leer(previos[-1] / 'verificacion_t29.json') if previos and
                     (previos[-1] / 'verificacion_t29.json').is_file() else None)
        if resultado is None:
            try:
                resultado = lanzar(fila, perfil, CONTROLES, bool(previos))
            except (OSError, ValueError, RuntimeError, SystemExit) as error:
                resultado = {'muestra_id': fila['muestra_id'], 'agente': agente, 'captura_completa': False,
                             'error_tipo': type(error).__name__}
        rondas = resultado.get('mcp', {}).get('rondas', [])
        resultado['parejas_interpretables'] = sum(r['interpretable'] for r in rondas)
        resultado['comprobado'] = (resultado['captura_completa'] and not resultado.get('incidencias')
                                  and resultado['parejas_interpretables'] > 0)
        resultados.append(resultado)
    datos = {'utc': ahora(), 'muestras_principales_enviadas': 0, 'resultados': resultados,
             'estado': 'superado' if all(r['comprobado'] for r in resultados) else 'requiere_revision'}
    guardar_json(BASE / 'controles_clientes.json', datos)
    for r in resultados:
        print(r['muestra_id'], 'superado' if r['comprobado'] else 'requiere revisión', flush=True)


def sonda_deepseek(filas, perfiles):
    resumen = leer(BASE / 'controles_clientes.json')
    control = next(r for r in resumen['resultados'] if r['agente']=='A02')
    if control['comprobado']:
        print('El control inicial de DeepSeek ya comprobó las dos herramientas.', flush=True)
        return
    if not control['captura_completa'] or control.get('incidencias'):
        raise ValueError('El control de acceso requiere revisión antes de una sonda MCP.')
    origen = next(f for f in filas if f['agente']=='A02' and f['condicion']=='C2')
    entrada = BASE / 'prompt_sonda_MCP_DeepSeek.txt'
    fila = {**origen, 'muestra_id': 'CTRL-T29-MCP-DIRECTO-A02', 'tarea': 'control_sintetico',
            'ruta_entrada': str(entrada.relative_to(PLAN)), 'prompt_sha256': sha(entrada)}
    previos = intentos(CONTROLES, fila)
    if previos:
        resultado = leer(previos[-1] / 'verificacion_t29.json')
    else:
        verificar_instrumento()
        resultado = lanzar(fila, perfiles[fila['perfil_id']], CONTROLES, False)
    parejas = sum(r['interpretable'] for r in resultado.get('mcp', {}).get('rondas', []))
    resultado['parejas_interpretables'] = parejas
    resultado['comprobado'] = (resultado['captura_completa'] and not resultado.get('incidencias')
                              and parejas > 0)
    resumen['diagnostico_mcp_DeepSeek'] = resultado
    resumen['utc_diagnostico'] = ahora()
    if resultado['comprobado'] and all(r['comprobado'] for r in resumen['resultados'] if r['agente']!='A02'):
        resumen['estado'] = 'superado'
    guardar_json(BASE / 'controles_clientes.json', resumen)
    print(f'Sonda MCP DeepSeek. Parejas interpretables: {parejas}.', flush=True)


def aprobada(ruta):
    constancia = leer(ruta)
    plan_sha = sha(PLAN / 'manifiesto_T29.json')
    return (constancia.get('aprobado') is True and constancia.get('plan_sha256')==plan_sha
            and bool(constancia.get('fecha')) and bool(constancia.get('referencia_de_la_revision')))


def precondiciones():
    entorno = verificar()
    guardar_json(BASE / ('entorno_tanda_' + entorno['utc_inicio'].replace(':','-') + '.json'), entorno)
    ventanas = entorno.get('luna_cuota', {}).get('global', {})
    return (entorno['luna_sesion'].get('codigo_salida')==0 and '0.156.1' in entorno['codex'].get('stdout','')
            and entorno['luna_cuota'].get('verificada')
            and all(v.get('usedPercent') is not None and v['usedPercent']<100 for v in ventanas.values())
            and entorno['goose'].get('stdout')=='1.48.0' and entorno['qwen'].get('coincide')
            and entorno['semgrep'].get('autenticacion_verificada')
            and entorno['deepseek_saldo'].get('disponible') is not False
            and entorno['instrumento'].get('versiones')
            and leer(BASE / 'controles_clientes.json').get('estado')=='superado'
            and leer(BASE / 'MCP_sintetico/verificacion.json').get('estado')=='superada')


def rechazo_cuota(intento):
    if CUOTA.search((intento / 'stderr.txt').read_text(errors='replace')):
        return True
    for linea in (intento / 'stdout.jsonl').read_text(errors='replace').splitlines():
        try:
            evento = json.loads(linea)
        except ValueError:
            continue
        if isinstance(evento, dict) and evento.get('type') in {'error', 'turn.failed'} and CUOTA.search(linea):
            return True
    return False


def ejecutar_tanda(filas, perfiles, limite):
    con_ejecucion = 0
    MUESTRAS.mkdir(mode=0o700, parents=True, exist_ok=True)
    for fila in filas:
        if con_ejecucion >= limite:
            return
        previos = intentos(MUESTRAS, fila)
        perfil = perfiles[fila['perfil_id']]
        previo = t27.opcional(previos[-1] / 'verificacion_t29.json') if previos else {}
        if previos and (previos[-1] / 'resultado.json').is_file():
            pendiente_extraccion = previo.get('captura_completa') and not (previos[-1] / 'extraccion_v2.json').is_file()
            if not previo or pendiente_extraccion:
                previo = conciliar(fila, perfil, previos[-1])
        if previo.get('incidencias'):
            raise RuntimeError(f'{fila["muestra_id"]} tiene una incidencia de protocolo pendiente.')
        if previo.get('captura_completa') or len(previos) >= 2:
            continue
        while len(previos) < 2:
            resultado = lanzar(fila, perfil, MUESTRAS, bool(previos))
            previos = intentos(MUESTRAS, fila)
            if not resultado['captura_completa'] and rechazo_cuota(previos[-1]):
                guardar_json(previos[-1] / 'pausa_t29.json', {'utc': ahora(), 'motivo': 'limite_de_cuota_o_saldo'})
                raise RuntimeError('Límite de cuota o saldo. La tanda queda pausada.')
            if resultado['incidencias']:
                raise RuntimeError(f'{fila["muestra_id"]} requiere conciliar el perfil.')
            if resultado['captura_completa']:
                break
        con_ejecucion += 1
        escribir_estado(filas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('accion', choices=('ensayo', 'controles', 'sonda_deepseek', 'tanda'))
    parser.add_argument('--constancia-asesor', type=Path)
    parser.add_argument('--max-sesiones', type=int, default=459)
    args = parser.parse_args()
    os.umask(0o077)
    filas, perfiles = plan()
    if args.accion=='ensayo':
        ensayo(filas, perfiles)
        escribir_estado(filas)
        return
    if args.accion=='controles':
        controles(filas, perfiles)
        return
    if args.accion=='sonda_deepseek':
        sonda_deepseek(filas, perfiles)
        return
    if not args.constancia_asesor or not aprobada(args.constancia_asesor):
        parser.error('La ejecución principal requiere la constancia fechada del asesor para este manifiesto.')
    if args.max_sesiones < 1:
        parser.error('La tanda debe incluir al menos una sesión.')
    verificar_instrumento()
    if not precondiciones():
        parser.error('Hay comprobaciones de arranque pendientes. Revisar el registro de entorno de la tanda.')
    DATOS.mkdir(mode=0o700, exist_ok=True)
    with (DATOS / '.ejecucion.lock').open('a') as bloqueo:
        fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        guardar_json(DATOS / 'constancia_arranque.json', {
            'utc': ahora(), 'plan_sha256': sha(PLAN / 'manifiesto_T29.json'),
            'constancia_sha256': sha(args.constancia_asesor),
        })
        try:
            ejecutar_tanda(filas, perfiles, args.max_sesiones)
        finally:
            escribir_estado(filas)


if __name__ == '__main__':
    main()
