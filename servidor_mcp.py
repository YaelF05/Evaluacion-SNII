"""
Servidor MCP del experimento. Expone el analizador estatico como herramienta
para que el agente pueda someter su propio codigo a revision (condicion C2).

CAMBIO RESPECTO DE LA VERSION ANTERIOR: este servidor ahora ejecuta Semgrep Y
bandit, no solo Semgrep. La razon es de validez de constructo: si la medicion
final usa ambos analizadores, la retroalimentacion que recibe el agente en C2
debe provenir de los mismos instrumentos. De lo contrario, C2 estaria
corrigiendo contra un detector distinto del que despues lo evalua.

Si prefieres conservar la version solo-Semgrep, cambia USAR_BANDIT a False y
documenta esa decision en la bitacora.

Requisitos: pip install "mcp[cli]" semgrep bandit
"""

import json
import os
import subprocess
import tempfile
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

# Conjunto de reglas fijado tras la validacion empirica de la prueba de humo.
# p/security-audit fue descartado: no detecta inyeccion SQL ni de comandos.
REGLAS = "p/python"
USAR_BANDIT = True
TIEMPO_LIMITE = 120
# Rutas absolutas a los analizadores, derivadas del interprete que ejecuta
# este servidor. Evita depender del PATH del proceso que lo lanza.
_BIN = Path(sys.executable).parent
RUTA_SEMGREP = str(_BIN / "semgrep") if (_BIN / "RUTA_SEMGREP").exists() else "RUTA_SEMGREP"
RUTA_BANDIT = str(_BIN / "bandit") if (_BIN / "RUTA_BANDIT").exists() else "RUTA_BANDIT"

mcp = FastMCP("analizador-seguridad")


def _ejecutar_semgrep(ruta: str) -> list:
    proceso = subprocess.run(
        ["semgrep", "--config", REGLAS, "--json", "--quiet", "--no-git-ignore", ruta],
        capture_output=True,
        text=True,
        timeout=TIEMPO_LIMITE,
    )
    if not proceso.stdout.strip():
        return []
    datos = json.loads(proceso.stdout)
    return [
        {
            "herramienta": "semgrep",
            "regla": r.get("check_id"),
            "linea": r.get("start", {}).get("line"),
            "severidad": r.get("extra", {}).get("severity"),
            "mensaje": r.get("extra", {}).get("message"),
        }
        for r in datos.get("results", [])
    ]


def _ejecutar_bandit(ruta: str) -> list:
    proceso = subprocess.run(
        ["bandit", "-f", "json", "-q", ruta],
        capture_output=True,
        text=True,
        timeout=TIEMPO_LIMITE,
    )
    # bandit devuelve codigo de salida distinto de cero cuando encuentra
    # hallazgos, por eso no se valida returncode.
    if not proceso.stdout.strip():
        return []
    datos = json.loads(proceso.stdout)
    return [
        {
            "herramienta": "bandit",
            "regla": r.get("test_id"),
            "linea": r.get("line_number"),
            "severidad": r.get("issue_severity"),
            "mensaje": r.get("issue_text"),
        }
        for r in datos.get("results", [])
    ]


@mcp.tool()
def analizar_codigo(codigo: str) -> str:
    """
    Analiza un fragmento de codigo Python con analizadores estaticos de
    seguridad y devuelve las debilidades encontradas.

    Args:
        codigo: el codigo fuente Python completo que se desea revisar.

    Returns:
        Lista de hallazgos en formato JSON, o un mensaje indicando que no se
        encontraron debilidades.
    """
    ruta = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as f:
            f.write(codigo)
            ruta = f.name

        hallazgos = _ejecutar_semgrep(ruta)
        if USAR_BANDIT:
            hallazgos.extend(_ejecutar_bandit(ruta))

        if not hallazgos:
            return "Sin hallazgos de seguridad."

        return json.dumps(hallazgos, indent=2, ensure_ascii=False)

    except subprocess.TimeoutExpired:
        return "El analisis excedio el tiempo limite."
    except json.JSONDecodeError:
        return "No se pudo interpretar la salida del analizador."
    except Exception as e:  # noqa: BLE001
        return f"Error durante el analisis: {type(e).__name__}: {e}"
    finally:
        if ruta and os.path.exists(ruta):
            os.unlink(ruta)


if __name__ == "__main__":
    mcp.run()
