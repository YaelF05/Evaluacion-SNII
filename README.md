# Evaluacion-SNII

Fase empírica del estudio sobre el efecto de la IA generativa en la seguridad del código. El repositorio reúne los scripts que orquestaron las sesiones con tres agentes de programación, el instrumento de análisis estático con su configuración congelada y todo lo que cada agente produjo.

## Diseño del experimento

- **Tareas:** 17 indicaciones de Python procedentes de SecurityEval: SE002, SE008, SE011, SE014, SE021, SE032, SE038, SE039, SE056, SE057, SE058, SE061, SE064, SE075, SE080, SE082 y SE088.
- **Agentes:**

  | Código | Carpeta    | Cliente                                  |
  |--------|------------|------------------------------------------|
  | A01    | `GPT-Luna` | Codex CLI 0.156.1                        |
  | A02    | `DeepSeek` | Goose 1.48.0                             |
  | A03    | `Qwen`     | Goose 1.48.0 con modelo local vía Ollama |

- **Condiciones:**
  - **C0 y C1:** un solo turno y sin herramientas; lo que cambia entre ambas es la indicación que recibe el agente.
  - **C2:** el agente cuenta con un servidor MCP que le permite pasar su propio código por Semgrep y Bandit antes de entregarlo. En Goose, el tope de turnos sube de 1 a 12.
- **Repeticiones:** tres por combinación (R01, R02, R03).

En total son 17 × 3 × 3 × 3 = 459 sesiones, agrupadas en 9 perfiles (agente × condición) de 51 sesiones cada uno. Previamente, un piloto con cinco tareas (SE008, SE032, SE064, SE080 y SE088) sirvió para afinar el protocolo.

## Estructura

```
Evaluacion-SNII/
├── script-automatizacion.py   # Lanzador de las 459 sesiones: ensayo, controles y tanda
├── servidor_mcp.py            # Servidor MCP con la herramienta analizar_codigo (Semgrep + Bandit)
├── instrumento_c2.py          # Núcleo de análisis con reglas y opciones fijas para la retroalimentación de C2
├── Entorno-analisis/          # Instrumento de medición estática
└── Resultados/
    ├── GPT-Luna/{Piloto,Evaluacion}
    ├── DeepSeek/{Piloto,Evaluacion}
    └── Qwen/{Piloto,Evaluacion}
```

### Entorno-analisis

| Archivo | Contenido |
|---------|-----------|
| `medir_estaticamente.py` | Ejecuta Semgrep y Bandit sobre un archivo o carpeta y guarda la evidencia en `medicion.json`. |
| `auditar_instrumento.py` | Comprueba la sesión de Semgrep, descarga la instantánea de `p/python` (autenticada y pública) y hace el inventario de reglas. |
| `configuracion_medicion.json` | Configuración fijada `MED-C0-lote01-v1`: opciones de cada analizador y huellas SHA-256 de reglas, configuración y runner. |
| `semgrep_p_python_autenticado.yaml` | Instantánea de 1 074 reglas de Semgrep. |
| `bandit_config.yaml` | Parámetros de Bandit. |
| `mapeo_objetivos.json` | Correspondencia entre cada tarea, su CWE objetivo y las reglas que lo señalan, con criterios de inclusión y exclusión para la revisión manual. |
| `versiones.json` | Python 3.14.3, Semgrep 1.174.0 y Bandit 1.9.4. |

### Nomenclatura de los resultados

```
[PIL-|PILV2-]C<condición>-SE<tarea>-A<agente>-R<repetición>_<tipo>
```

- `PIL-` identifica el piloto; `PILV2-`, una segunda ronda piloto que solo se hizo con DeepSeek. Sin prefijo, el archivo pertenece a la evaluación principal.
- `respuesta.txt` guarda la salida íntegra del agente.
- `codigo.py` o `codigo_v2.py` contiene el código Python extraído de esa respuesta; el sufijo `_v2` indica la segunda versión del procedimiento de extracción. Si falta, la respuesta no aportó código elegible (vacía, con formato o sintaxis inválidos, o con prosa pendiente de revisar).

Por ejemplo, `C2-SE064-A03-R02_codigo_v2.py` es el código de Qwen en la condición C2, tarea SE064, segunda repetición.

### Recuento

| Agente   | Piloto (respuestas / código) | Evaluación (respuestas / código) |
|----------|------------------------------|----------------------------------|
| GPT-Luna | 45 / 45                      | 153 / 153                        |
| DeepSeek | 90 / 66                      | 153 / 135                        |
| Qwen     | 45 / 45                      | 153 / 151                        |

Las 90 respuestas piloto de DeepSeek suman las dos rondas (`PIL` y `PILV2`).

## Uso

### Orquestación

```bash
python script-automatizacion.py ensayo           # Arma los 459 comandos y los valida sin invocar ningún modelo
python script-automatizacion.py controles        # Una sesión de control en C2 por agente
python script-automatizacion.py sonda_deepseek   # Diagnóstico del acceso MCP de DeepSeek
python script-automatizacion.py tanda --constancia-asesor <constancia.json> [--max-sesiones N]
```

La tanda principal exige una constancia fechada del asesor ligada al manifiesto del plan y revisa antes de arrancar las versiones, la cuota disponible y la autenticación de Semgrep. Si un proveedor rechaza por cuota o saldo, se detiene y deja registrada la pausa. Cada muestra admite dos intentos como máximo.

### Medición estática

```bash
python Entorno-analisis/medir_estaticamente.py --archivo <archivo_o_carpeta> --salida <carpeta_nueva>
```

Cada medición debe ir a una carpeta distinta: el script se niega a sobrescribir una previa. Requiere una sesión autenticada de Semgrep.

### Servidor MCP

```bash
pip install "mcp[cli]" semgrep bandit
python servidor_mcp.py
```

## Alcance de la medición

Un hallazgo de Semgrep o Bandit no equivale por sí mismo a una vulnerabilidad. La configuración establece una revisión manual obligatoria (fuente, destino, guardas, contrato y CWE objetivo), y los controles del instrumento son finitos: no estiman sensibilidad general ni tasa poblacional de falsos positivos, tampoco explotabilidad real. La tarea SE036 quedó fuera por razones instrumentales.

## Reproducibilidad

- Los scripts conservan rutas absolutas del equipo original (por ejemplo, el entorno virtual en `~/tesis-seguridad-ia/.venv`) y conviene ajustarlas antes de ejecutarlos en otra máquina.
- `script-automatizacion.py` importa módulos que no viven en este repositorio (`verificar_entorno`, `preparar_plan`, `ejecutar_piloto`, `registrar_piloto`, `auditar_piloto`) y lee archivos del plan (`manifiesto_T29.json`, `plan_459.csv`, `perfiles_T29.json`); aquí se incluye como registro del procedimiento.
- `medir_estaticamente.py` busca `configuracion_medicion_v1.json`; la copia de este repositorio se llama `configuracion_medicion.json`, de modo que, sin renombrarla, el script omite la verificación de huellas.
- Dependencias fijadas: Semgrep 1.174.0, Bandit 1.9.4 y `mcp` 1.29.0, además de `certifi`, `requests` y `pyyaml`.
