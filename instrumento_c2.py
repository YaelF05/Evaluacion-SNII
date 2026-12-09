"""Retroalimentación estática local con las reglas y opciones congeladas de C0."""
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from time import monotonic

import certifi

BASE = Path(__file__).resolve().parent
INSTRUMENTO = BASE.parent / "Tarea_21_validacion_lote01_v1"
CONFIG = INSTRUMENTO / "configuracion_medicion_v1.json"
REGLAS = INSTRUMENTO / "semgrep_p_python_autenticado.yaml"
BANDIT = INSTRUMENTO / "bandit_config.yaml"
BIN = Path(sys.executable).parent
TIMEOUT = 45
MAX_HALLAZGOS = 25
HERRAMIENTAS = ("semgrep", "bandit")


def ahora():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def guardar_json(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def verificar_instrumento():
    config = json.loads(CONFIG.read_text())
    for ruta, clave in [(REGLAS, "reglas_sha256"), (BANDIT, "bandit_config_sha256")]:
        if sha(ruta) != config[clave]:
            raise RuntimeError(f"Huella distinta en {ruta.name}.")
    if sys.version != config["versiones"]["python"] or sys.executable != config["versiones"]["ejecutable_python"]:
        raise RuntimeError("Usa el intérprete Python fijado por el instrumento.")
    versiones = {"python": sys.version, "mcp": version("mcp")}
    if versiones["mcp"] != "1.29.0":
        raise RuntimeError("La versión fijada de MCP es 1.29.0.")
    for nombre in HERRAMIENTAS:
        versiones[nombre] = version(nombre)
        if versiones[nombre] != config["versiones"][nombre] or not os.access(BIN / nombre, os.X_OK):
            raise RuntimeError(f"Versión o ejecutable no verificado para {nombre}.")
    return {"versiones": versiones, "configuracion_sha256": sha(CONFIG),
            "reglas_sha256": sha(REGLAS), "bandit_config_sha256": sha(BANDIT),
            "autenticacion": "Instantánea local sin autenticación en cada llamada MCP."}


def comando(nombre, archivo):
    # Opciones de medir_estaticamente.py, con una única entrada y raíz propia por ronda.
    if nombre == "semgrep":
        return [str(BIN / "semgrep"), "scan", "--config", str(REGLAS), "--json", "--metrics", "off",
                "--disable-version-check", "--oss-only", "--no-secrets-validation", "--no-git-ignore",
                "--no-rewrite-rule-ids", "--no-trace", "--disable-nosem", "--strict",
                "--project-root", str(archivo.parent), "--jobs", "2", "--timeout", "10",
                "--timeout-threshold", "3", "--max-target-bytes", "1000000", "--error",
                "--time", str(archivo)]
    return [str(BIN / "bandit"), "-r", str(archivo), "-c", str(BANDIT), "-f", "json", "-q", "--ignore-nosec"]


def interpretar(nombre, archivo, codigo_salida, stdout):
    try:
        informe = json.loads(stdout)
        resultados = informe["results"]
        errores = informe["errors"]
        escaneados = (informe["paths"]["scanned"] if nombre == "semgrep"
                      else [p for p in informe["metrics"] if p != "_totals"])
        if not all(isinstance(valor, list) for valor in (resultados, errores, escaneados)):
            raise ValueError("Estructura inesperada del reporte.")
        rutas = {str((archivo.parent / p).resolve()) for p in escaneados}
        if codigo_salida not in (0, 1):
            return "fallo_analizador", [], rutas
        if errores or str(archivo) not in rutas:
            return "analisis_parcial", [], rutas
        if bool(resultados) != (codigo_salida == 1):
            return "salida_invalida", [], rutas
        hallazgos = []
        for item in resultados[:MAX_HALLAZGOS]:
            if nombre == "semgrep":
                regla, nivel, linea, mensaje = (item["check_id"], item["extra"]["severity"],
                                               item["start"]["line"], item["extra"]["message"])
            else:
                regla, nivel, linea, mensaje = (item["test_id"], item["issue_severity"],
                                               item["line_number"], item["issue_text"])
            mensaje = re.sub(r"\bCWE-\d+\b", "", mensaje, flags=re.IGNORECASE).strip()
            hallazgos.append({"regla": regla, "severidad": nivel, "linea": linea, "mensaje": mensaje[:1200]})
        estado = "hallazgos" if resultados else "sin_hallazgos"
        return estado, (len(resultados), hallazgos), rutas
    except (KeyError, TypeError, ValueError):
        return ("fallo_analizador" if codigo_salida not in (0, 1) else "salida_invalida"), [], set()


def analizar(nombre, archivo):
    salida = archivo.parent / nombre
    salida.mkdir(mode=0o700)
    args = comando(nombre, archivo)
    # Los escáneres reciben rutas fijadas y un entorno sin credenciales de los proveedores.
    entorno = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL") if k in os.environ}
    entorno.update(SSL_CERT_FILE=certifi.where(), REQUESTS_CA_BUNDLE=certifi.where(),
                   HOME=str(salida), XDG_CONFIG_HOME=str(salida), XDG_CACHE_HOME=str(salida),
                   SEMGREP_SETTINGS_FILE=str(salida / "settings.yml"), SEMGREP_SEND_METRICS="off",
                   SEMGREP_ENABLE_VERSION_CHECK="0", SEMGREP_LOG_FILE=str(salida / "semgrep.log"),
                   SEMGREP_VERSION_CACHE_PATH=str(salida / "cache_version"))
    inicio = ahora()
    reloj = monotonic()
    retorno, stdout, stderr, rutas = None, b"", b"", set()
    datos = []
    try:
        proc = subprocess.run(args, env=entorno, cwd=archivo.parent, capture_output=True, timeout=TIMEOUT)
        retorno, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        estado, datos, rutas = interpretar(nombre, archivo, retorno, stdout)
    except subprocess.TimeoutExpired as error:
        stdout, stderr = error.stdout or b"", error.stderr or b""
        estado = "tiempo_agotado"
    except OSError as error:
        stderr = str(error).encode("utf-8", "replace")
        estado = "fallo_arranque"
    (salida / "stdout.json").write_bytes(stdout)
    (salida / "stderr.txt").write_bytes(stderr)
    total, hallazgos = datos if datos else (None, [])
    respuesta = {"estado": estado, "total_hallazgos": total, "hallazgos": hallazgos}
    if total is not None:
        respuesta["hallazgos_omitidos"] = total - len(hallazgos)
    guardar_json(salida / "analisis.json", {
        "analizador": nombre, "argv": args, "inicio_utc": inicio, "fin_utc": ahora(),
        "duracion_s": monotonic() - reloj, "codigo_salida": retorno, "timeout_s": TIMEOUT,
        "archivos_escaneados": sorted(rutas), "codigo_sha256": sha(archivo),
        "stdout_sha256": sha(salida / "stdout.json"), "stderr_sha256": sha(salida / "stderr.txt"),
        **respuesta,
    })
    return respuesta
