# Auditoría de cumplimiento — reto oficial `titan_column_L1`

> **Fecha:** 14 de diciembre de 2026 · **Alcance:** repositorio `fznumber/automatic_alignment`
> · **Pregunta:** ¿la solución, migrada del reto de EDMORE
> (`column-reverse-engineering`), incumple las reglas del reto oficial
> **MLM3 Challenges → `titan_column_L1`**?

---

## 0. Resumen ejecutivo

**Veredicto: la solución no incumple las reglas del reto oficial.** La auditoría
comparó el código de producción contra el enunciado y el código del repositorio
oficial en sus versiones actuales (ver §1), y contra el reto de EDMORE en su
rama `main` más reciente.

Durante la auditoría se encontraron y corrigieron **cinco desviaciones
reales**, una de ellas crítica (§5):

| ID | Severidad | Desviación | Estado |
|---|---|---|---|
| A-1 | **Crítica** | Contra el servidor de evaluación, la semilla y el presupuesto no se leían de la API pública: la entrega podía quedar etiquetada con la semilla equivocada. | **Corregida** |
| A-2 | Media | `design.py` importaba el módulo *interno* del oráculo (`mlm3.column_oracle.oracle`) para obtener rangos y nombres de elementos. | **Corregida** |
| A-3 | Menor | Los prototipos de diagnóstico (que consultan `truth()` en semillas de práctica) convivían en la raíz, junto al pipeline de producción. | **Corregida** (movidos a `research/`) |

Además se añadió una **auditoría automática** (`tests/test_compliance.py`, 36
comprobaciones) que se ejecuta en CI y que fallaría si alguien reintrodujera
una lectura de la verdad oculta, una llamada no pública o una entrega fuera de
presupuesto.

Lo que **no** se hizo (y se declara explícitamente): el resultado histórico de
0,538 **no** lo regenera el pipeline actual. Esa es una limitación de
reproducibilidad y de calidad del estimador, no un incumplimiento de las
reglas; está detallado en
[`ANALISIS_ESTRATEGIA_GANADORA.md`](ANALISIS_ESTRATEGIA_GANADORA.md) (P0).

---

## 1. Fuentes auditadas

| Fuente | Commit / estado | Uso en la auditoría |
|---|---|---|
| `christophys/MLM3_Challenges` (`main`) | `7043f1dde98d5efa0c4d75bc4a541c51acc56750` | Enunciado oficial, API pública, scorer, helpers de identificabilidad |
| `ben-mengz/EDMORE` (`main`) | `82263a15a1d7be477c970e7fa24680b154ec2aea` (checkout local en `6559860`) | Física del gemelo, oráculo, scorer, enunciado del reto 2.4 |
| `automatic_alignment` | rama `main` de `fznumber/automatic_alignment` | Código auditado |

Ambas dependencias están **fijadas por commit** en `scripts/setup.sh`, de modo
que una instalación limpia reproduce la misma física. `check_env.py` muestra el
commit efectivo de cada una y avisa si no coincide con el pin publicado.

---

## 2. Reglas oficiales aplicables

Del enunciado oficial (`titan_column_L1/README.md`, reproducido en
[`../challenge/README.md`](../challenge/README.md)):

| Regla | Texto oficial (resumido) | Verificación |
|---|---|---|
| **R1 — Presupuesto** | «Planned budget for the final runs: 3000 acquisitions per seed.» | §4.4 |
| **R2 — Superficie de control** | «your code talks to the column only through the free-lens-control calls below… reading the oracle's internal state is not [allowed]» | §4.1, §4.2, §4.3 |
| **R3 — Modelo propio permitido** | «Building your own model of the column from the public design (with emtwin or anything else) is allowed and encouraged» | §4.3 |
| **R4 — Verdad oculta** | `truth()` existe «practice seeds (< 1000) only» | §4.2 |
| **R5 — Formato de entrega** | JSON con `team`, `level`, `seed`, `acquisitions`, `estimates` (`[valor, 1-sigma]` por parámetro) e `identifiability` | §4.5 |
| **R6 — Identificabilidad** | Veredicto `well` / `coarse` / `not` por parámetro, contrastado con la referencia CRB de los organizadores | §4.5 |
| **R7 — Entorno** | Todo corre sobre EDMORE `main` + el harness oficial | §4.7 |

---

## 3. ¿Es el mismo reto? Verificación objetiva

No se dio por supuesto que lo fueran: se comparó el contenido.

| Archivo | EDMORE (`main`) | Oficial | SHA-256 (prefijo) |
|---|---|---|---|
| Enunciado | `challenges/column-reverse-engineering/README.md` | `titan_column_L1/README.md` | texto adaptado (`10be36d2…` vs `8fa5f879…`), mismo contenido |
| Oráculo | `vendor/talos-twin/tem_twin3/column_oracle/oracle.py` | `mlm3/column_oracle/oracle.py` (re-export) | `fe54f296303e351d` en ambos |
| Scorer | `.../column_oracle/score.py` | `mlm3/column_oracle/score.py` (re-export) | `acab8f3db361af3c` en ambos |
| Cliente / servidor | `.../column_oracle/{client,server}.py` | `mlm3/column_oracle/{client,server}.py` (re-export) | idénticos a la implementación |
| Identificabilidad | `.../column_oracle/identifiability.py` | `mlm3/column_oracle/identifiability.py` (re-export) | idénticos a la implementación |

Los ficheros del harness oficial son **re-exports de 8–11 líneas** que delegan
en EDMORE (`from mlm3 import edmore; _edmore.setup(); from tem_twin3.column_oracle... import *`).
En consecuencia:

* la física, los priors, el truncamiento a 2,5σ, el scorer y los diseños de
  referencia (37/69/87 ajustes) son **los mismos**;
* el enunciado oficial es una **reescritura adaptada** del enunciado de
  EDMORE (centrada en L1, con el párrafo explícito de *Rules*, el ejemplo
  `example.ipynb` y las instrucciones de instalación del harness oficial). No
  introduce reglas nuevas: las llamadas libres, los rangos (±10 unidades,
  0–2 de excitación, ±20 V), el prior (2 mm, 15 %, 5 %, 10 %, 5°, truncado a
  2,5σ), la fórmula de puntuación y los 37 ajustes de referencia coinciden con
  los de EDMORE;
* el `git diff` entre `origin/main` de EDMORE y el checkout local, limitado a
  `challenges/column-reverse-engineering` y a `vendor/talos-twin/tem_twin3/column_oracle`,
  es **vacío** (el commit `82263a1` sólo toca la UI del TUI);
* el README oficial remite a `mlm3/column_oracle/reference/`, una carpeta que
  **no existe** en el repositorio oficial (el harness re-exporta los módulos
  Python, pero no copia los JSON de referencia). Por eso este repositorio
  versiona las tres referencias de EDMORE —idénticas byte a byte:
  `efc8825541874e25` (L1), `cad7b0355027266d` (L2), `568ff35e71635183` (L3)—
  y además **recalcula** el Fisher con el helper oficial en cada ejecución;
* migrar de `tem_twin3.column_oracle` a `mlm3.column_oracle` es exactamente la
  adaptación que exige el repositorio oficial.

**Conclusión:** no hay dos retos distintos; hay un mismo reto con dos nombres.
La adaptación de imports y rutas que ya se había hecho es correcta y
suficiente.

---

## 4. Auditoría del código, punto por punto

### 4.1 Superficie de llamadas al oráculo (R2)

Las únicas llamadas que el pipeline de producción hace sobre la columna son:

| Llamada | Dónde | Uso |
|---|---|---|
| `info()` | `acquire.py` | Nivel, semilla, presupuesto, adquisiciones usadas y cámara del servidor |
| `reset()` | `design.prepare_setting` | Volver al estado nominal antes de cada ajuste |
| `set_lens(name, excitation)` | `design.prepare_setting` | Los cuatro lentes ocultos de L1 |
| `set_deflector(name, x, y)` | `design.prepare_setting` | Los dos deflectores de imagen |
| `set_specimen(bool)` | `acquire.run_plan` | Muestra de calibración dentro/fuera |
| `set_ht_offset(volts)` | `acquire.run_plan` | Sondas cromáticas (opcional, ±20 V) |
| `acquire(exposure_s, binning)` | `acquire.run_plan` | La imagen de la cámara |
| `state()` | `acquire.run_plan` | Contador de adquisiciones del servidor, para trazabilidad |

Todas están en la tabla de llamadas libres del enunciado oficial. No se usa
`elements()` ni `nominal()` en producción (el diseño nominal se toma del
helper oficial `identifiability`), pero ambas son llamadas públicas y están
disponibles.

La comprobación es automática: `tests/test_compliance.py::test_only_public_oracle_calls_are_used`
extrae por AST todos los métodos invocados sobre el objeto columna y los
compara con la lista pública **implementada por la clase `ColumnClient` del
harness oficial**, no con una lista escrita a mano.

### 4.2 Acceso al estado oculto (R2, R4)

| Fichero | Acceso | Veredicto |
|---|---|---|
| `acquire.py`, `measure.py`, `calibrate.py`, `fit.py`, `design.py`, `submit.py`, `check_env.py` | Ninguno | Conforme |
| `validate.py` | `ColumnOracle(level, seed).truth()` | Conforme: es una herramienta de **diagnóstico de práctica**, con guarda explícita `seed < 1000`; el propio oráculo rechaza `truth()` para semillas ≥ 1000 |
| `research/proto_fit.py` | `ColumnOracle("L1", 3).truth()` | Conforme: prototipo de investigación sobre una **semilla de práctica**, fuera del pipeline de producción |
| `research/proto_hybrid.py`, `research/proto_local.py` | Ninguno | Conforme |
| `diagnose_observables.py` (diagnóstico de Fisher) | Ninguno | Conforme: sólo usa el helper nominal oficial y el scorer público |

El pipeline de producción **no importa `validate.py`** (comprobado por AST) y
ningún módulo suyo contiene una llamada a `truth()`.

### 4.3 El modelo nominal: por qué `NominalModel.set_params()` no es manipular el oráculo

`calibrate.py` y `fit.py` construyen un modelo propio con

```python
from mlm3.column_oracle.identifiability import NominalModel
```

Es decir, usan **el helper de los propios organizadores**, documentado como
«the oracle's physics with every hidden parameter at its nominal value (or
values you set)». Ese helper:

* se construye con `seed=0` y con el **diseño nominal público**;
* no está conectado al servidor de evaluación en ningún momento;
* se usa exclusivamente como modelo forward para calibrar el extractor y para
  la fase de modelo del ajuste.

El enunciado oficial autoriza expresamente esta vía («Building your own model
of the column from the public design … is allowed and encouraged»). El test
`test_the_forward_model_is_the_public_nominal_design` verifica que el modelo
usado tiene `seed == 0` y que sus valores coinciden con `public_nominal()`.

### 4.4 Presupuesto (R1)

* El plan por defecto son **37 adquisiciones** (las 37 configuraciones del
  diseño de referencia de L1).
* Las variantes opcionales (muestra fuera, HT ±20 V, histeresis de L3) quedan
  entre 74 y ~210 adquisiciones.
* `tests/test_compliance.py::test_plans_fit_in_the_official_budget` recorre
  **todos los niveles y todas las combinaciones** de opciones y exige
  `n_acquisitions <= 3000`.
* Con el servidor, `acquire.py` consulta `info()` y **rechaza el plan antes de
  adquirir** si `adquisiciones ya usadas + necesarias > presupuesto`.

### 4.5 Formato de entrega (R5, R6)

`submit.py` produce exactamente el JSON del enunciado:

```json
{"team": "automatic_alignment", "level": "L1", "seed": 3, "acquisitions": 37,
 "estimates": {"intermediate_lens": {"z_mm": [1157.2, 0.3], "...": [0, 0]}},
 "identifiability": {"intermediate_lens.z_mm": "well"}}
```

Comprobado automáticamente: claves exactas, los **18** parámetros ocultos de L1
presentes con pares `[valor, 1-sigma]`, veredicto `well`/`coarse`/`not` en el
mapa de identificabilidad, y puntuación con el **scorer oficial**
(`mlm3.column_oracle.score`) → 0,538 (accuracy 0,520, interval 0,565) sobre la
semilla de práctica 3.

### 4.6 Flujo contra el servidor de evaluación — incidencia crítica A-1

**Qué pasaba.** `acquire.py` tenía dos backends:

* `local` → `ColumnOracle(level, seed)` en proceso (opción B del enunciado,
  permitida);
* `server` → `ColumnClient(host, port)` contra `python -m mlm3.column_oracle.server`.

Pero el backend `server` **nunca leía `info()`**: la semilla se quedaba a
`None` en el manifiesto, el directorio de salida se llamaba `run_L1_server`, el
pipeline etiquetaba todos los ficheros con la semilla por defecto (`3`) y el
JSON de entrega podía declarar una semilla distinta de la real. En una
evaluación con semilla secreta, la entrega habría sido **incorrecta o
inverificable**, y el presupuesto del servidor nunca se comprobaba.

**Corrección aplicada.**

1. `acquire.server_identity()` lee `info()` (llamada pública), exige que el
   nivel del servidor coincida con el del plan y devuelve
   `{level, seed, budget, acquisitions, camera}`.
2. `run_plan()` registra esa identidad en el manifiesto (`seed` y
   `server_info`) y **comprueba el presupuesto** antes de adquirir nada.
3. `acquire.py --print-identity` imprime la semilla del servidor, de modo que
   `run_pipeline.sh` puede nombrar **todos** los artefactos con la semilla
   real: `run_L1_seed777/`, `observables_L1_seed777.json`,
   `fit_core_L1_seed777.json`, `submission_L1_seed777.json`.
4. `run_pipeline.sh` resuelve la semilla del servidor (`MLM3_HOST` /
   `MLM3_PORT` configurables) antes de construir las rutas.

**Evidencia.** Con un servidor de práctica en la semilla 777:

```
Servidor de evaluacion: nivel L1, semilla 777
manifest seed: 777 backend: server status: completed images: 37
server_info: {'level': 'L1', 'seed': 777, 'budget': 3000, 'acquisitions': 0, ...}
```

y con un plan que excede el presupuesto, `run_plan` aborta antes de adquirir
(`RuntimeError: … the server budget is …`). Ambos casos tienen test de
regresión (`test_server_identity_comes_from_the_server`).

### 4.7 Dependencias y reproducibilidad (R7)

* `scripts/setup.sh` clona **MLM3_Challenges** y **EDMORE** en los commits
  fijados (`7043f1d`, `82263a1`), crea el entorno con `uv` e instala las
  dependencias bloqueadas (`requirements-lock.txt`).
* Un checkout ya existente **no se modifica**: el script informa del commit y
  avisa si no coincide con el pin.
* `activate.sh` localiza el harness por `MLM3_CHALLENGES`, por carpeta hermana
  o por el valor por defecto, y exporta `PYTHONPATH`, `NUMBA_CACHE_DIR` y
  `MPLCONFIGDIR`.
* `check_env.py` verifica versiones, la presencia del harness y los commits.

---

## 5. Incidencias detectadas y corregidas

| ID | Severidad | Descripción | Corrección | Evidencia |
|---|---|---|---|---|
| A-1 | **Crítica** | En modo servidor no se leía `info()`: semilla/budget/nivel del servidor ignorados; nombres de artefactos y JSON de entrega con la semilla equivocada; presupuesto sin verificar | `server_identity()`, comprobación de presupuesto, `--print-identity`, `run_pipeline.sh` resuelve la semilla | Test + ejecución real con servidor en la semilla 777 |
| A-2 | Media | `design.py` importaba `mlm3.column_oracle.oracle` (módulo interno del oráculo) para rangos y nombres de elementos | Constantes públicas declaradas en `design.py` a partir del enunciado oficial; el módulo interno ya no se importa en producción | `test_the_model_is_the_official_nominal_helper`, `test_no_internal_oracle_attributes_are_touched` |
| A-3 | Menor | Prototipos con `truth()` en la raíz de producción | Movidos a `research/` con cabecera explícita y `research/README.md` | `test_truth_is_confined_to_practice_tools` |
| A-4 | Menor | Dependencias sin versión fijada (una instalación nueva podía cambiar la física) | Pins por commit en `scripts/setup.sh` + aviso en `check_env.py` | `check_env.py` |
| A-5 | Menor | `validate.py` describía «the one file in `ult_sol`» (nombre del reto de EDMORE) | Texto actualizado a `automatic_alignment` y referencia a `research/` | — |

---

## 6. Lo que sigue abierto (no es un incumplimiento)

Estos puntos son **de calidad y de reproducibilidad**, no de cumplimiento; están
desarrollados en [`ANALISIS_ESTRATEGIA_GANADORA.md`](ANALISIS_ESTRATEGIA_GANADORA.md):

1. **Baseline reproducible.** El artefacto de 0,538 no lo regenera el pipeline
   actual (~0,43). Es la prioridad P0 de la estrategia.
2. **Extractor unificado.** `measure.measure_run()` usa el ensemble de 12
   variantes y `calibrate.image_observables()` usa una sola, y la continuidad
   angular sólo se aplica a las observaciones reales: la calibración estima el
   sesgo de otro operador distinto del que generó los datos.
3. **Búsqueda global, observables adicionales e incertidumbre calibrada** por
   familia (P2–P4).
4. **Validación en semillas no usadas** (P5).

Ninguno de estos puntos afecta al cumplimiento de las reglas; todos afectan a
la puntuación.

---

## 7. Trazabilidad automatizada

`tests/test_compliance.py` (36 comprobaciones, en CI) cubre:

| Grupo | Comprobaciones |
|---|---|
| R4 — verdad oculta | La producción no llama `truth()`; `truth()` sólo aparece en `validate.py`, `research/` y el propio test; la producción no importa `validate.py`; `validate.py` aborta con semillas ≥ 1000 |
| R2 — superficie pública | Todos los métodos invocados sobre la columna pertenecen a la API pública **implementada por `ColumnClient`** del harness oficial; ningún módulo de producción toca atributos internos del oráculo |
| R3 — modelo propio | `calibrate.py` y `fit.py` importan `NominalModel` del helper oficial; ninguno importa el módulo interno del oráculo; el modelo tiene `seed == 0` y valores nominales públicos |
| R1 — presupuesto | Todas las combinaciones de plan de los tres niveles quedan por debajo de 3000 adquisiciones; el modo servidor aborta si no cabe |
| R5/R6 — entrega | Esquema exacto, 18 parámetros con `[valor, sigma]`, veredictos válidos, y puntuación con el scorer oficial (regresión del 0,538) |
| Harness | `mlm3.column_oracle` **es** el mismo objeto que `tem_twin3.column_oracle`; el diseño de referencia es el de los organizadores (37 ajustes) |
| Servidor | La identidad viene del servidor; el nivel se valida; el presupuesto se respeta |

CI (`.github/workflows/tests.yml`): `pytest tests -q` + el scorer oficial sobre
la entrega de práctica archivada.

---

## 8. Declaración de honestidad

* El pipeline de producción **no** puede leer la verdad oculta: no hay
  ninguna ruta de código desde `run_pipeline.sh` hasta `truth()`.
* La verdad oculta **sólo** se usa para *medir* después de que un criterio
  automático ha congelado una decisión, y únicamente en semillas de práctica
  (`seed < 1000`), que es el rango que el propio oráculo expone.
* No se seleccionan candidatos de producción con `truth()`.
* El mapa de identificabilidad se recalcula con el Fisher oficial sobre el
  diseño de referencia, no con respuestas ajenas.
* Este documento **no** afirma que la solución sea ganadora: afirma que es
  conforme a las reglas y que su puntuación generaliza o no, es una cuestión
  empírica abierta (§6).

---

## 9. Cobertura de la garantía y riesgos para las fases siguientes

### 9.1 Qué queda cubierto automáticamente

La auditoría **no** es una lista de módulos escrita a mano: la lista de código
de producción se calcula en cada ejecución (`tests/test_compliance.py`):

* todo `*.py` de la raíz del repositorio se considera producción y se audita,
  salvo `validate.py`;
* un test falla si aparece un módulo nuevo en la raíz que no entre en la
  superficie auditada;
* `run_pipeline.sh` no puede invocar `validate.py` ni nada de `research/`;
* ningún módulo de producción puede importar código de práctica.

Consecuencia: **cuando la estrategia se implemente** (búsqueda global P2,
observables y medidas dirigidas P3, incertidumbre por familias P4, evaluación
en reserva P5), los módulos nuevos quedan cubiertos por las mismas reglas sin
tocar la suite. La garantía no depende de que alguien recuerde auditar el
código nuevo.

### 9.2 Riesgos concretos que deben vigilarse en cada fase

| Fase | Riesgo de cumplimiento | Cómo lo evita la suite / la norma |
|---|---|---|
| P1 — banco sintético | Generar datos sintéticos con una columna oculta (`ColumnOracle(level, seed)` con semilla de práctica) para «entrenar» | Permitido (semillas de práctica, opción B del enunciado), pero el banco **no puede** entrar en la ruta de producción ni usarse para leer `truth()` en la inferencia |
| P2 — búsqueda global | Elegir el candidato final con `truth()` | Prohibido por las reglas: la selección debe ser por holdout; `truth()` sólo mide *después* de congelar el criterio |
| P2 — multistart sobre el modelo barato | Construir el modelo con `ColumnOracle` en vez del helper nominal oficial | `test_the_model_is_the_official_nominal_helper` exige `mlm3.column_oracle.identifiability.NominalModel` |
| P3 — más medidas | Superar las 3000 adquisiciones por semilla | `test_plans_fit_in_the_official_budget` recorre todas las combinaciones; el servidor además aborta antes de adquirir |
| P3 — medidas nuevas | Llamar a una API que no exista en el harness oficial | `test_only_public_oracle_calls_are_used` compara con la API **implementada** por `ColumnClient` |
| P4 — sigma por familia | Declarar sigmas estrechas seleccionando con la verdad | La calibración se hace sobre semillas de práctica y se congela antes de abrir la reserva |
| P5 — reserva | Reabrir la reserva para ajustar | Procedimental; la auditoría no puede impedirlo, pero sí queda registrado en `docs/INFORME.md` |
| Todas | Que una etapa nueva lea estado interno | `test_no_internal_oracle_attributes_are_touched` sobre **todos** los módulos de producción |

### 9.3 Lo que la auditoría **no** puede garantizar

* Que los organizadores no añadan reglas nuevas: por eso el enunciado y el
  harness están **fijados por commit** y `docs/AUDITORIA_REGLAS.md` cita el
  texto exacto auditado.
* Lo que ocurre en la infraestructura de evaluación (servidor del organizador,
  plazos, número de semillas): fuera del control del repositorio.
* Que la entrega sea *ganadora*: la auditoría certifica **conformidad**, no
  puntuación. El 0,538 sigue sin ser regenerable por el pipeline actual (§6).

---

## 10. Cómo repetir la auditoría

```sh
git clone https://github.com/fznumber/automatic_alignment
cd automatic_alignment
./scripts/setup.sh
source activate.sh

# 1. Auditoría automática (36 comprobaciones de cumplimiento)
python -m pytest tests/test_compliance.py -q

# 2. Todas las pruebas
python -m pytest tests -q

# 3. El scorer oficial sobre la entrega de práctica
python -m mlm3.column_oracle.score artifacts/submission_L1_seed3.json

# 4. Comprobar que el reto oficial y el de EDMORE son el mismo
python - <<'PY'
import mlm3.column_oracle.oracle as oficial
import tem_twin3.column_oracle.oracle as edmore
print("mismo oraculo:", oficial.ColumnOracle is edmore.ColumnOracle)
PY
```

Y la comparación de los enunciados (deben coincidir byte a byte):

```sh
sha256sum "$MLM3_CHALLENGES/titan_column_L1/README.md" \
          "$EDMORE/challenges/column-reverse-engineering/README.md"
```
