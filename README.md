# automatic_alignment

Solución del equipo **Tilcayos** para el reto oficial **Titan column, level 1: the projection system** (Challenge 2.4) de la *ML in Microscopy Hackathon 3*. Estima la geometría oculta de la columna de proyección de un TEM Titan 300 a partir de **37 imágenes** (de un presupuesto de 3000), usando un modelo físico de la columna y análisis de imagen. No hay caja negra.

> **Entrega final (17-dic-2026):** [`submissions/titan-l1/`](submissions/titan-l1/README.md) contiene el documento de 2 páginas, el vídeo de 2 minutos, la submission, el mapa de identificabilidad y los resultados en tres semillas.

- Reto oficial: [`christophys/MLM3_Challenges/titan_column_L1`](https://github.com/christophys/MLM3_Challenges/tree/main/titan_column_L1) (copia local en [`challenge/README.md`](challenge/README.md))
- Harness: [`mlm3.column_oracle`](https://github.com/christophys/MLM3_Challenges/tree/main/mlm3/column_oracle) · Modelo físico: EDMORE / `emtwin`
- Nivel implementado: **L1**, 18 parámetros ocultos

---

## 1. El reto en 30 segundos

Están ocultas la posición, el semi-ancho del campo Glaser y la ganancia de cuatro lentes (difracción, intermedia, proyectoras 1 y 2), además de la posición, la ganancia y la rotación de bobina de dos deflectores de imagen. En total son 18 números. Solo se puede excitar cada elemento por separado y fotografiar una rejilla cruzada de 463 nm con la cámara BM-Ceta. Para cada parámetro hay que entregar `[valor, 1σ]` y un veredicto de identificabilidad (`well`, `coarse` o `not`).

```text
score = 0,6 · mean(accuracy) + 0,4 · mean(interval score)
accuracy_j = max(0, 1 − |error_j| / σ_prior,j)
```

Entregar el diseño nominal sin ajustar da un score de ≈0,4. El desempate favorece a quien use menos adquisiciones.

![Imágenes reales de la rejilla con distintas excitaciones](docs/figures/imagenes.png)

*Cada lente cambia la magnificación, el tamaño del disco iluminado y la rotación de la rejilla. Con la proyectora 2 a 1,10 el periodo de la rejilla baja a 2,9 px, cerca del límite de Nyquist (2 px). Esa imagen resulta ser la clave del problema (§4).*

## 2. Resultados

Mismo protocolo congelado en las tres semillas de práctica. Los datos están en [`submissions/titan-l1/results.json`](submissions/titan-l1/results.json) y se regeneran con `research/deliverable_results.py`.

| Semilla de práctica | Nominal | Mediana de 4 ajustes | **Entregado (mediana + contracción)** | Accuracy |
|---|---:|---:|---:|---:|
| 3 | 0,414 | 0,584 | **0,578** | 0,537 |
| 777 | 0,470 | 0,294 | 0,429 | 0,361 |
| 5 | 0,398 | 0,206 | 0,378 | 0,291 |
| **Media** | 0,427 | 0,361 | **0,461** | 0,396 |

```text
$ python -m mlm3.column_oracle.score submissions/titan-l1/submission_L1_seed3.json
score 0.578  (accuracy 0.537, interval 0.639)
```

![Score por semilla: nominal, mediana y mediana con contracción](docs/figures/resultados_semillas.png)

**Lectura honesta:**

- La media queda +0,034 por encima del nominal, pero esa ganancia sale de la semilla 3. En las semillas 777 y 5 el protocolo queda **por debajo** del nominal. Con tres semillas la mejora **no es significativa**.
- Sin la contracción hacia el prior, el método es **peor que no hacer nada** (0,361 frente a 0,427). La contracción no es un retoque: es lo que hace el método seguro.
- El artefacto histórico de 0,538 ([`artifacts/submission_L1_seed3.json`](artifacts/submission_L1_seed3.json)) se conserva como regresión. El pipeline actual no lo regenera con una sola corrida, pero lo supera en la semilla 3.

![Accuracy de cada miembro, de la mediana y de la mediana contraída](docs/figures/miembros_vs_mediana.png)

*En la semilla 3 la mediana supera a todos sus miembros: cada ajuste falla en parámetros distintos y la mediana se queda con la mayoría que acierta. En las semillas 777 y 5 los miembros son malos y se parecen entre sí, así que la mediana no puede corregirlos. Ahí la contracción hacia el nominal limita el daño, pero no lo evita del todo.*

![Evolución de la accuracy en la semilla 3](docs/figures/evolucion_semilla3.png)

*Cómo se llegó al resultado en la semilla 3. Primero se retiró un filtro propio que borraba la única imagen de la proyectora 2. Después se usó el documento de observables del extractor de 12 variantes. Por último se combinaron cuatro ajustes con la mediana.*

## 3. Cómo funciona

```mermaid
flowchart TD
    A["Diseño: 37 configuraciones del organizador"] -->|"37 de 3000 adquisiciones, solo llamadas públicas"| B["Imágenes de la rejilla de 463 nm"]
    B --> C1["Extractor rápido"]
    B --> C2["Extractor ensemble de 12 variantes"]
    C1 --> D["5 observables por imagen: centro del haz x/y, log M, radio del envolvente, rotación"]
    C2 --> D
    S["Imágenes simuladas por el modelo público"] --> K["Calibración del sesgo del extractor"]
    D --> K
    K -->|"objetivo = observado − simulado + modelo"| F
    subgraph F["4 ajustes Gauss-Newton dentro de la caja del prior ±2,5σ"]
        F1["ensemble · core"]
        F2["ensemble · core · +2 iteraciones"]
        F3["rápido · core"]
        F4["rápido · full"]
    end
    F --> M["Mediana componente a componente"]
    M --> R["Contracción hacia el nominal: RMS 0,8 σ_p"]
    R --> O["Submission: valores, σ = 0,5 σ_p y mapa de identificabilidad"]
```

| Paso | Archivo | Por qué |
|---|---|---|
| Diseño | `design.py` | Reproduce las 37 configuraciones del análisis Fisher oficial. Con los 12 observables ideales, los 18 parámetros salen `well` (CRB ≤ 2 % del prior). |
| Adquisición | `acquire.py` | Reanudable. El manifiesto registra comandos, exposición, binning, HT, corriente y contador del servidor. Contra el servidor lee la semilla con `info()`. |
| Observables | `measure.py` | Análisis puro de imagen; no importa el oráculo. Los flags de calidad (`near_nyquist`, …) se registran, pero **nunca borran datos** (ver §4). |
| Calibración | `calibrate.py` | Pasa el mismo extractor por imágenes simuladas para que su sesgo se cancele en el objetivo. |
| Miembros | `ensemble_members.py` | Cuatro ajustes que solo difieren en elecciones ciegas: extractor, 3 o 5 observables y presupuesto de iteraciones. |
| Agregación | `aggregate_candidates.py` | Mediana componente a componente más la contracción hacia el prior. No lee la verdad. |
| Entrega | `submit.py` | σ declarado = 0,5 σ_p constante y mapa de identificabilidad de [`submissions/titan-l1/identifiability_L1.json`](submissions/titan-l1/identifiability_L1.json). |

## 4. Qué aprendimos

Los detalles y las cifras de cada punto están en [`docs/INFORME_ANALISIS_Y_HALLAZGOS.md`](docs/INFORME_ANALISIS_Y_HALLAZGOS.md).

1. **La información está en los datos; el ajuste aterriza en el sitio equivocado.** En nuestra estimación el posterior local es de 0,009 σ_p (mediana), pero los seis peores parámetros fallan por 1,5–2,2 σ_p. La verdad tiene menos coste que nuestra estimación (114 frente a 229), pero a lo largo del camino recto entre ambas el coste sube 54× (§3, §6.1, §6.11). Esto es compatible con multimodalidad o con un desajuste entre el modelo público y la columna oculta. No indica falta de información.
2. **El 82 % de esa barrera es una sola entrada:** el `log M` de la imagen con `projector_lens_2 = 1.10`. Es la única configuración que excita fuertemente esa lente, y su periodo de rejilla es de 2,9 px (Nyquist: 2 px) (§6.10).
3. **Dos bugs propios bloqueaban el solver.** Un filtro de flags (`BLOCKED_FLAGS`) borraba justo esa imagen: con él la accuracy era 0,12, sin él 0,33 (§5.5). Una guarda de máscara exigía igualdad exacta y congelaba el descenso precisamente en la región buena (§6.4).
4. **Combinar funciona mejor que seleccionar.** El coste no predice la accuracy (Spearman −0,107 sobre 128 muestras del prior). Aun así, la mediana de ajustes que fallan en parámetros distintos supera a cada uno de ellos (§6.13–6.14).
5. **El par de extractores coherente es el peor.** Con el mismo extractor en los datos reales y en los simulados se obtiene el menor coste y la peor accuracy (0,19 frente a 0,41) (§6.15).
6. **El ajuste por modelo sobre-dispara.** En la semilla 777 la estimación se aleja 1,67 σ_p (RMS) del nominal, cuando la verdad está a 0,96 σ_p. La contracción hacia el prior lo corrige sin usar la verdad (§6.17–6.18).

![Perfil del coste entre la estimación y la verdad](docs/figures/barrera.png)

*Puntos 1 y 2. Coste de datos a lo largo de la recta que va de la mejor estimación a la verdad oculta (semilla 3). La verdad está en el suelo de ruido, pero en medio el coste sube 54×. Casi toda esa subida es una sola entrada: la magnificación de la imagen con la proyectora 2 a 1,10. Se ve en esta recta; no demuestra por sí sola que existan cuencas separadas.*

![Coste frente a accuracy en 128 muestras del prior](docs/figures/coste_vs_accuracy.png)

*Punto 4. Sobre 128 puntos muestreados del prior, el coste del objetivo no ordena la accuracy: el mejor punto por coste tiene accuracy 0,34 y el mejor por accuracy (0,46) cuesta diez veces más. Por eso el protocolo combina candidatos en vez de elegir el de menor coste.*

![Curva de la contracción hacia el prior](docs/figures/contraccion.png)

*Punto 6. Score total en función del objetivo de la contracción, con los miembros de producción. Las cruces son el resultado sin contracción y las líneas punteadas, el nominal de cada semilla. Con estos miembros la media es casi plana entre 0,4 y 0,8 (0,462–0,468). El valor 0,8 se congeló antes con otro conjunto de miembros, y no se reajusta sobre estas semillas porque el leave-one-seed-out mostró que afinarlo generaliza peor. Contraer más (0,4–0,5) habría ayudado a las semillas 777 y 5 y perjudicado a la 3: es justo el tipo de decisión que no se puede tomar mirando la verdad.*

### Identificabilidad

Los veredictos salen del Fisher de **nuestro** diseño y **nuestras** medidas: 37 configuraciones × 5 observables, con el ruido oficial. Las 12 magnitudes de lentes son `well`. La posición y la ganancia de los dos deflectores son `coarse`, porque un deflector desplaza el haz según *ganancia × brazo de palanca hasta la cámara*: si solo se mide el centro del haz, ambas magnitudes son casi degeneradas. Con los 12 observables ideales del organizador, el mismo diseño da los 18 `well`.

![Identificabilidad: CRB relativo al prior por parámetro](docs/figures/identificabilidad.png)

### Probado y descartado

Cada regla tuvo que pasar una comprobación previa en las tres semillas (§6.16–6.21):

| Idea | Resultado |
|---|---|
| σ a partir de la dispersión entre miembros | Descartada: no correlaciona con el error (r = −0,08) |
| σ según la distancia al nominal | Descartada: mejora 1 de 3 semillas |
| Recortar residuos a 3σ en un ajuste directo | Mejor estimador individual en la semilla 3 (0,50), pero mejora 1 de 3 semillas → no entra |
| Quitar el modo común de los residuos | Peor que sin él (accuracy 0,40 frente a 0,44 en la semilla 3); se para en el primer paso |
| Afinar el objetivo de la contracción por semilla | Generaliza peor (leave-one-seed-out 0,453 frente a 0,473–0,481 con cualquier valor fijo) |
| Búsqueda aleatoria desde el prior | 128 muestras, ninguna por debajo del coste del artefacto archivado |

### Limitaciones y siguiente paso

<img src="docs/figures/errores_por_parametro.png" alt="Error por parámetro y semilla" width="430" align="right">

- Solo hay tres semillas de práctica y la varianza entre semillas es alta.
- Los errores se concentran en la cadena acoplada de lentes de imagen (ganancia de la intermedia, semi-ancho de la proyectora 1, ganancia de la proyectora 2) y en la posición de los deflectores (figura).
- El σ declarado es constante y se queda corto en los peores parámetros. Todavía no depende del mapa de identificabilidad.
- **Siguiente paso físico**, con llamadas permitidas y unas decenas más de adquisiciones:
  - escaleras de excitación de cada lente, para que `projector_lens_2` no dependa de una sola imagen cerca de Nyquist;
  - binning 1 y menor magnificación en esa configuración, para recuperar el segundo armónico;
  - pasos de los deflectores sin muestra en 2–3 estados distintos de las lentes, para separar posición y ganancia.

<br clear="right">

## 5. Instalación

Requisitos: Python 3.12, [`uv`](https://docs.astral.sh/uv/) y Git.

```bash
./scripts/setup.sh        # clona MLM3_Challenges y EDMORE fijados por commit, crea .venv y ejecuta check_env.py
source activate.sh
```

Si se prefiere hacerlo a mano:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements-lock.txt
source activate.sh
python check_env.py
```

Las dependencias se buscan como repositorios hermanos (`../MLM3_Challenges`, `../EDMORE`) o en las rutas de las variables `MLM3_CHALLENGES` y `EDMORE`. `activate.sh` fija `OPENBLAS_NUM_THREADS=1`: sin eso, cada worker abre decenas de hilos y la máquina se satura.

## 6. Ejecución

### Pipeline local de práctica

```bash
source activate.sh
./run_pipeline.sh L1 3           # ≈3 h por semilla con 12 workers; escribe outputs/submission_L1_seed3.json
python -m mlm3.column_oracle.score outputs/submission_L1_seed3.json
```

Variables de ajuste: `FIT_WORKERS`, `FIT_ITERATIONS`, `FIT_MEMBERS`, `FIT_FLOOR` (σ, por defecto 0,5), `FIT_SHRINK` (por defecto 0,8) y `TEAM`. Los valores por defecto son los de la entrega y están congelados.

### Servidor oficial de evaluación

```bash
# terminal 1, desde MLM3_Challenges
export EDMORE=/ruta/a/EDMORE
python -m mlm3.column_oracle.server --level L1 --seed 3 --port 8790

# terminal 2, aquí
source activate.sh
./run_pipeline.sh L1 3 server
```

El backend `server` usa únicamente `mlm3.column_oracle.client.ColumnClient`, el mismo camino que en la evaluación. La semilla se lee del servidor, no del argumento.

### Adquisición reanudable

```bash
python acquire.py --plan outputs/design_L1_rich.json --output outputs/run_L1_seed3 --backend local --seed 3
```

Una corrida interrumpida se reanuda sin volver a adquirir. Si no adquiere nada, el manifiesto queda byte a byte igual. Si cambia el plan, hay que usar `--overwrite`.

### Material de entrega

```bash
python research/deliverable_results.py --json submissions/titan-l1/results.json   # tabla de 3 semillas (lee truth, solo práctica)
python research/make_readme_figures.py                                            # figuras de este README (docs/figures/)
python submissions/titan-l1/make_figures.py                                       # figuras (necesita outputs/run_L1_seed3)
python submissions/titan-l1/video/build_video.py                                  # vídeo (necesita red para la voz TTS)
```

## 7. Pruebas y cumplimiento

```bash
source activate.sh
python -m pytest tests -q        # 167 pruebas, ≈45 s en una máquina sin carga
```

- **El pipeline de producción nunca llama a `truth()`.** Solo `validate.py` y `research/` la consultan, y únicamente en semillas de práctica (`< 1000`), para puntuar fuera de línea.
- `tests/test_compliance.py` audita de forma estática y dinámica que el código de producción solo use la API que implementa `ColumnClient`, que respete el presupuesto y que la entrega tenga el esquema oficial.
- El extractor de imagen es análisis puro y no importa el oráculo.
- Los artefactos registran SHA-256 de código, plan, manifiesto y observables. Hay tests que fallan si un artefacto queda desfasado respecto al código.
- Auditoría completa: [`docs/AUDITORIA_REGLAS.md`](docs/AUDITORIA_REGLAS.md). §4.8 explica por qué combinar candidatos no es seleccionar con la verdad.

## 8. Estructura

```text
automatic_alignment/
├── design.py · acquire.py · measure.py · calibrate.py · fit.py   # cadena de producción
├── ensemble_members.py      # miembros independientes del ensemble
├── aggregate_candidates.py  # mediana + contracción al prior (sin verdad)
├── submit.py                # JSON de entrega (σ y mapa de identificabilidad)
├── diagnose_observables.py  # Fisher de los conjuntos de 3, 5 y 12 observables
├── validate.py              # puntuación fuera de línea, solo semillas de práctica
├── check_env.py             # verificación del entorno y de los commits fijados
├── run_pipeline.sh          # pipeline completo (7 pasos)
├── submissions/titan-l1/    # entrega final: PDF, vídeo, submission, resultados, figuras
├── research/                # diagnósticos fuera de producción (pueden leer truth en práctica)
├── tests/                   # unitarias, integración y cumplimiento
├── artifacts/               # resultados y diagnósticos versionados con procedencia
├── reference/               # análisis Fisher oficiales L1–L3
├── scripts/                 # setup, demo e informe HTML
├── challenge/README.md      # enunciado oficial
└── docs/                    # informe, auditoría, estrategia y bitácora
```

Las imágenes brutas (≈300 MB) no se versionan: se regeneran con `run_pipeline.sh` o `acquire.py`.

## 9. Documentación

| Documento | Contenido |
|---|---|
| [`submissions/titan-l1/README.md`](submissions/titan-l1/README.md) | Entrega final (en inglés) |
| [`docs/INFORME_ANALISIS_Y_HALLAZGOS.md`](docs/INFORME_ANALISIS_Y_HALLAZGOS.md) | Informe consolidado: diagnósticos, hallazgos, decisiones y validación en tres semillas |
| [`docs/AUDITORIA_REGLAS.md`](docs/AUDITORIA_REGLAS.md) | Cumplimiento de las reglas, incidencias y garantías |
| [`docs/ANALISIS_ESTRATEGIA_GANADORA.md`](docs/ANALISIS_ESTRATEGIA_GANADORA.md) | Estrategia con prioridades, puertas y criterios de abandono |
| [`docs/INFORME.md`](docs/INFORME.md) | Bitácora histórica |
| [`docs/SOLUTION_GUIDE.md`](docs/SOLUTION_GUIDE.md) | Manual de la implementación original de EDMORE |
| [`docs/DEMO.md`](docs/DEMO.md) | Guion de la demo interna (16-dic; algunas cifras son anteriores a la entrega) |

<details>
<summary>Historial de resultados en la semilla 3 (contexto, no vigente)</summary>

| Resultado | Accuracy | Interval | Total | Nota |
|---|---:|---:|---:|---|
| Pipeline entregado (4 miembros + contracción) | 0,5367 | 0,6393 | **0,5777** | vigente |
| Mediana de 4 miembros armados a mano | 0,5302 | 0,6278 | 0,5692 | validación del protocolo |
| Artefacto archivado | 0,5203 | 0,565 | 0,538 | no regenerable con una sola corrida |
| Ajuste directo con recorte a 3σ | 0,4991 | 0,5799 | 0,5314 | mejor individual; mejora 1 de 3 semillas |
| Modelo con documento `ensemble_12` | 0,4098 | 0,5633 | 0,4712 | mejor miembro |
| Modelo `core` sin `BLOCKED_FLAGS` | 0,3288 | — | — | tras corregir el filtro |
| Modelo con `BLOCKED_FLAGS` (v4) | 0,1151 | 0,1781 | 0,1403 | bug, retirado el 15-dic |
| Nominal | 0,3662 | 0,4697 | 0,4076 | referencia (suelo de σ 0,4) |

</details>

## 10. Dependencias, licencia y atribución

El código se publica bajo [Apache License 2.0](LICENSE). Dependencias externas:

- [`christophys/MLM3_Challenges`](https://github.com/christophys/MLM3_Challenges): harness, oráculo y scorer.
- [`ben-mengz/EDMORE`](https://github.com/ben-mengz/EDMORE): `emtwin` y TEM twin, Apache-2.0.

`scripts/setup.sh` fija `MLM3_Challenges` en `7043f1dde98d5efa0c4d75bc4a541c51acc56750` y EDMORE en `82263a15a1d7be477c970e7fa24680b154ec2aea`. El checkout local de los experimentos tenía EDMORE en `6559860a193bcef9bdbfcf98dce2b82838ca4afa`. `check_env.py` informa de ambos estados y los verifica.
