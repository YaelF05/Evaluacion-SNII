from pathlib import Path
from datetime import datetime, timezone
import argparse, ast, hashlib, importlib.metadata as md, json, os, subprocess, sys, time
import certifi
from auditar_instrumento import auth_status

BASE=Path(__file__).resolve().parent
BIN=Path('/Users/yaelfrancotoledo/tesis-seguridad-ia/.venv/bin')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,value):Path(p).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def run(target,output):
    target=Path(target).resolve();output=Path(output).resolve();output.mkdir(parents=True,exist_ok=True)
    if (output/'medicion.json').exists():
        raise SystemExit('Ya existe una medición en esta carpeta. Usar otra salida para conservar cada intento.')
    expected=sorted(target.rglob('*.py')) if target.is_dir() else [target]
    config=BASE/'semgrep_p_python_autenticado.yaml'
    bandit_config=BASE/'bandit_config.yaml'
    pinned=BASE/'configuracion_medicion_v1.json'
    if pinned.exists():
        fixed=json.loads(pinned.read_text())
        if sha(config)!=fixed['reglas_sha256'] or sha(bandit_config)!=fixed['bandit_config_sha256'] or sha(__file__)!=fixed['runner_sha256']:
            raise SystemExit('La configuración de medición cambió. Versionar y validar antes de continuar.')
        for name in ['semgrep','bandit']:
            if md.version(name)!=fixed['versiones'][name]:raise SystemExit('Cambió la versión de '+name)
    env=os.environ.copy()
    env.update(SSL_CERT_FILE=certifi.where(),REQUESTS_CA_BUNDLE=certifi.where(),SEMGREP_SEND_METRICS='off',
               SEMGREP_ENABLE_VERSION_CHECK='0',SEMGREP_LOG_FILE=str(output/'semgrep.log'),
               SEMGREP_VERSION_CACHE_PATH=str(output/'cache_version'))
    # El estado de sesión se conserva, sin exportar su token a los artefactos.
    auth,_=auth_status();save(output/'autenticacion_previa.json',auth)
    if not auth.get('autenticacion_verificada'):raise SystemExit('Autenticación no verificada; no se interpreta la medición.')
    commands={
        'semgrep':[str(BIN/'semgrep'),'scan','--config',str(config),'--json','--metrics','off',
            '--disable-version-check','--oss-only','--no-secrets-validation','--no-git-ignore',
            '--no-rewrite-rule-ids','--no-trace','--disable-nosem','--strict','--project-root',str(target if target.is_dir() else target.parent),
            '--jobs','2','--timeout','10','--timeout-threshold','3','--max-target-bytes','1000000','--error','--time',str(target)],
        'bandit':[str(BIN/'bandit'),'-r',str(target),'-c',str(bandit_config),'-f','json','-q','--ignore-nosec']}
    measurement={'inicio_utc':datetime.now(timezone.utc).isoformat(),'target':str(target),
        'archivos':{str(p):sha(p) for p in expected},'reglas_sha256':sha(config),'bandit_config_sha256':sha(bandit_config),
        'versiones':{'semgrep':md.version('semgrep'),'bandit':md.version('bandit'),'python':sys.version},'herramientas':{}}
    syntax_errors=[]
    for source in expected:
        try: ast.parse(source.read_bytes())
        except (SyntaxError,UnicodeError) as error:
            syntax_errors.append({'archivo':str(source),'tipo':type(error).__name__,'linea':getattr(error,'lineno',None)})
    measurement['errores_sintaxis_independientes']=syntax_errors
    measurement['runner_sha256']=sha(__file__)
    for tool,args in commands.items():
        begin=time.monotonic()
        try:
            proc=subprocess.run(args,env=env,cwd=BASE,capture_output=True,timeout=180)
        except subprocess.TimeoutExpired as err:
            (output/(tool+'.json')).write_bytes(err.stdout or b'')
            (output/(tool+'_stderr.txt')).write_bytes(err.stderr or b'')
            measurement['herramientas'][tool]={'argv':args,'timeout':True,'evaluable':False}
            save(output/'medicion.json',measurement)
            raise SystemExit('Timeout del analizador; no interpretar como cero.')
        (output/(tool+'.json')).write_bytes(proc.stdout)
        (output/(tool+'_stderr.txt')).write_bytes(proc.stderr)
        report=json.loads(proc.stdout)
        scanned=report.get('paths',{}).get('scanned',[]) if tool=='semgrep' else [p for p in report.get('metrics',{}) if p!='_totals']
        scanned={str(Path(p).resolve()) for p in scanned}
        errors=report.get('errors',[])
        measurement['herramientas'][tool]={'argv':args,'returncode':proc.returncode,'duracion_s':time.monotonic()-begin,
            'errores':errors,'archivos_escaneados':sorted(scanned),'archivos_faltantes':sorted(set(map(str,expected))-scanned),
            'hallazgos':len(report.get('results',[])), 'salida_sha256':sha(output/(tool+'.json')),
            'evaluable':proc.returncode in [0,1] and not errors and set(map(str,expected))<=scanned}
        if tool=='semgrep':
            measurement['herramientas'][tool]['reglas_activas']=report.get('time',{}).get('rules',[])
            measurement['herramientas'][tool]['skipped_rules']=report.get('skipped_rules',[])
            measurement['herramientas'][tool]['motor']=report.get('engine_requested')
        save(output/'medicion.json',measurement)
    measurement['fin_utc']=datetime.now(timezone.utc).isoformat()
    measurement['evaluable']=not syntax_errors and all(t['evaluable'] for t in measurement['herramientas'].values())
    save(output/'medicion.json',measurement)
    print(json.dumps({'archivos':len(expected),'evaluable':measurement['evaluable'],
        'herramientas':{k:{x:v[x] for x in ['returncode','hallazgos','evaluable']} for k,v in measurement['herramientas'].items()}},ensure_ascii=False))
    return measurement

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archivo',type=Path,default=BASE/'casos')
    parser.add_argument('--salida',type=Path,default=BASE/'evidencia_controles')
    args=parser.parse_args();run(args.archivo,args.salida)
