from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.metadata as md, json, os, sys
import certifi, requests, yaml

BASE = Path(__file__).resolve().parent
OLD = BASE.parent / 'Tarea_20_SecurityEval/revision_cobertura/semgrep_p_python_original.yaml'

def sha(data): return hashlib.sha256(data).hexdigest()
def save(name, value):
    (BASE/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')

def auth_status():
    settings = Path.home()/'.semgrep/settings.yml'
    token = os.environ.get('SEMGREP_APP_TOKEN')
    if not token and settings.is_file():
        token = (yaml.safe_load(settings.read_text()) or {}).get('api_token')
    record = {'fecha_utc': datetime.now(timezone.utc).isoformat(), 'token_presente': bool(token)}
    if not token:
        record['autenticacion_verificada'] = False
        return record, None
    session = requests.Session()
    session.verify = certifi.where()
    session.headers.update({'Authorization': 'Bearer '+str(token), 'User-Agent': 'Semgrep/'+md.version('semgrep')})
    response = session.get('https://semgrep.dev/api/agent/deployments/current', timeout=25)
    record.update(http_status=response.status_code,
                  autenticacion_verificada=response.ok and isinstance(response.json().get('deployment',{}).get('id'), int))
    return record, session

def main():
    BASE.mkdir(exist_ok=True)
    save('versiones.json', {'fecha_utc': datetime.now(timezone.utc).isoformat(), 'python': sys.version,
         'ejecutable_python': sys.executable, 'semgrep': md.version('semgrep'), 'bandit': md.version('bandit')})
    try:
        auth, session = auth_status()
        save('autenticacion.json', auth)
        if not auth['autenticacion_verificada']:
            raise RuntimeError('No se verificó la sesión Semgrep.')
        url = 'https://semgrep.dev/c/p/python'
        headers = {'Accept': 'application/json'}
        snapshots = {}
        for label in ['autenticado','publico']:
            requester = session if label == 'autenticado' else requests.Session()
            response = requester.get(url, headers=headers, timeout=30, verify=certifi.where())
            response.raise_for_status()
            try:
                obj = response.json()
                obj = obj if 'rules' in obj else obj['rule_config']
                raw = obj.encode() if isinstance(obj,str) else (json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode()
            except ValueError:
                raw = response.content
            config = yaml.safe_load(raw)
            rules = config['rules']
            name = 'semgrep_p_python_'+label+'.yaml'
            (BASE/name).write_bytes(raw)
            snapshots[label] = {'archivo': name, 'sha256': sha(raw), 'reglas': len(rules),
                'ids': sorted(r['id'] for r in rules), 'url': response.url,
                'descarga_utc': datetime.now(timezone.utc).isoformat(), 'http_status': response.status_code}
        old = yaml.safe_load(OLD.read_bytes())['rules']
        oldids = {r['id'] for r in old}
        newids = set(snapshots['autenticado']['ids'])
        save('procedencia_reglas.json', {'consulta':url, 'version_semgrep_cliente':md.version('semgrep'),
            'snapshots': snapshots, 'snapshot_T20_sha256':sha(OLD.read_bytes()), 'snapshot_T20_reglas':len(old),
            'nuevas_frente_T20':sorted(newids-oldids),'retiradas_frente_T20':sorted(oldids-newids),
            'solo_autenticado':sorted(newids-set(snapshots['publico']['ids'])),
            'credenciales_exportadas':False, 'modelos_invocados':0})
        inventory = []
        for rule in yaml.safe_load((BASE/snapshots['autenticado']['archivo']).read_bytes())['rules']:
            inventory.append({'id':rule['id'],'mode':rule.get('mode','search'),
                'cwe':rule.get('metadata',{}).get('cwe',[]),'metadata':rule.get('metadata',{}),
                'sha256_json_canonico':sha(json.dumps(rule,sort_keys=True,separators=(',',':')).encode())})
        save('inventario_reglas.json',inventory)
        print(json.dumps({'autenticacion':auth['autenticacion_verificada'],'reglas_autenticadas':len(newids),
            'reglas_publicas':snapshots['publico']['reglas'],'reglas_T20':len(old),
            'nuevas':len(newids-oldids),'retiradas':len(oldids-newids)},ensure_ascii=False))
    except Exception as error:
        # No se imprimen cabeceras, credenciales ni cuerpos de errores HTTP.
        save('incidencia_auditoria.json',{'tipo':type(error).__name__,'mensaje':'No se completó la auditoría de acceso y reglas.'})
        print(type(error).__name__+': auditoría incompleta',file=sys.stderr)
        raise SystemExit(1)

if __name__=='__main__': main()
