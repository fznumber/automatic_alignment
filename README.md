# automatic_alignment

Solución para el reto oficial **Titan column, level 1: the projection system** de la *ML in Microscopy Hackathon 3* (Challenge 2.4), con artefactos de práctica y regresiones verificables.

- Reto oficial: [`christophys/MLM3_Challenges/titan_column_L1`](https://github.com/christophys/MLM3_Challenges/tree/main/titan_column_L1)
- Harness usado: [`mlm3.column_oracle`](https://github.com/christophys/MLM3_Challenges/tree/main/mlm3/column_oracle)
- Simulador físico: EDMORE / `emtwin` / TEM twin
- Nivel implementado: **L1**, 18 parámetros ocultos

Este repositorio contiene la solución migrada desde la implementación original de EDMORE (`challenges/column-reverse-engineering/ult_sol`) y adaptada al API oficial `mlm3.column_oracle`.

## Resultados

> **Entrega final (17-dic):** [`submissions/titan-l1/`](submissions/titan-l1/README.md) — documento de 2 páginas, vídeo, submission y mapa de identificabilidad.
> Pipeline vigente (4 miembros → mediana → contracción 0,8 → σ = 0,5 σ_p), mismas reglas en las 3 semillas de práctica:
>
> | Semilla | Nominal | **Pipeline** |
> |---|---:|---:|
> | 3 | 0,414 | **0,578** (scorer oficial) |
> | 777 | 0,470 | 0,429 |
> | 5 | 0,398 | 0,378 |
> | Media | 0,427 | **0,461** |
>
> La ganancia media (+0,034) sale de la semilla 3; en 777 y 5 queda por debajo del nominal. No es significativa con tres semillas.

Tabla histórica (contexto; las cifras de arriba son las vigentes):

| Resultado | Accuracy | Interval | Total | Adquisiciones |
|---|---:|---:|---:|---:|
| **Protocolo de mediana (4 miembros), semilla 3** | **0,5302** | **0,6278** | **0,5692** | 37; **regenerable y ciego** — scorer oficial `score 0.569` |
| Artefacto archivado, semilla 3 | 0,5203 | 0,565 | 0,538 | 37; histórico, ya superado |
| Modelo con documento `ensemble_12`, semilla 3 | 0,4098 | — | — | 37; mejor corrida individual |
| **Línea base vigente, etapa de modelo `core`** | **0,3288** | — | — | 37; una sola corrida sin ensemble |
| **Línea base vigente, etapa de modelo `full`** | **0,2926** | — | — | 37; supera a su referencia histórica (0,2700) |
| Pipeline v4 con `BLOCKED_FLAGS`, etapa de modelo | 0,1151 | 0,1781 | 0,1403 | 37; estado anterior, **retirado el 15-dic** |
| Pipeline v4 con `BLOCKED_FLAGS`, una iteración directa | 0,1151 | 0,2039 | 0,1506 | 37; ningún paso mejora el objetivo |
| Línea base limpia pre-v2, etapa de modelo | 0,2152 | 0,2952 | 0,2472 | 37; histórico |
| Línea base limpia pre-v2, una iteración directa | 0,2137 | 0,3065 | 0,2508 | 37 |
| Etapa directa histórica, semilla 3 | 0,4258 | 0,4979 | 0,4547 | 37 |
| Etapa directa histórica, semilla 5 | 0,1697 | 0,3730 | 0,2510 | 37 |
| Baseline nominal, semilla 3 | 0,3662 | 0,4697 | 0,4076 | 0 |

El pipeline vigente (`./run_pipeline.sh L1 3`) produce la fila de arriba: **ensemble de miembros independientes + mediana componente a componente**, sin leer `truth()` en ninguna parte de la inferencia.

```bash
source activate.sh
python -m mlm3.column_oracle.score outputs/submission_L1_seed3.json
```

> **Aviso honesto:** el protocolo está validado en **una sola semilla** (la 3). La generalización a la semilla 777 está en curso y la semilla 5 es obligatoria antes de declararlo ganador — el histórico cae allí a 0,1697.

La submission archivada está en [`artifacts/submission_L1_seed3.json`](artifacts/submission_L1_seed3.json) y se conserva como regresión: **el 0,538 no lo regenera una sola corrida**, pero la mediana de cuatro miembros sí lo supera (0,5692). Los detalles están en [`docs/ANALISIS_ESTRATEGIA_GANADORA.md`](docs/ANALISIS_ESTRATEGIA_GANADORA.md) y [`docs/INFORME_ANALISIS_Y_HALLAZGOS.md`](docs/INFORME_ANALISIS_Y_HALLAZGOS.md).

El diagnóstico actual de `research/diagnose_objective.py` evalúa el coste directo con los mismos datos: nominal ≈1,2·10⁷, \(\theta\) archivado ≈165 y baseline pre-v2 ≈3,9·10⁵. La salida versionada está en [`artifacts/diagnose_objective_v3.json`](artifacts/diagnose_objective_v3.json). Esto sitúa el principal cuello de botella en la búsqueda de cuencas y el punto de partida, no en adquirir más imágenes.

## Método

El problema inverso estima posición, semi-ancho de campo y ganancia de cuatro lentes, además de posición, ganancia y rotación de dos deflectores.

```text
diseño experimental (37 estados)
        ↓
adquisición de imágenes
        ↓
observables: centro del haz, magnificación, radio del envolvente y rotación
        ↓
calibración del extractor de imagen con el modelo público
        ↓
ajuste por modelo → ajuste directo del operador de medida
        ↓
estimaciones + incertidumbres + mapa de identifiabilidad
```

Puntos principales:

1. **Diseño de referencia oficial:** 37 configuraciones que reproducen el diseño del análisis Fisher/Cramér–Rao del organizador; no implican que las 12 observables idealizadas se obtengan con una sola imagen por estado.
2. **Sin acceso a la verdad oculta durante la inferencia:** solo se usan la API pública, el diseño nominal y las imágenes adquiridas.
3. **Calibración del sesgo del extractor:** las imágenes del modelo público se procesan con la misma variante rápida y la misma referencia angular real que la medición en el árbol de trabajo v2.
4. **Ajuste en dos etapas:** un ajuste al modelo público más rápido y un ajuste directo del operador de medida.
5. **Baseline global de incertidumbre:** sigma declarado = máximo entre la curvatura posterior y `0.4 × sigma_prior`; es una calibración de una sola semilla, no una incertidumbre multifuente validada.

La desviación posterior oficial (CRB regularizado por el prior) usa 12 observables públicos idealizados; el ajuste usa 3 o 5 y solo una imagen por estado. El diagnóstico reproducible de desviación posterior (CRB regularizado por el prior), con comparaciones de ruido común y sensibilidad de centro/ángulo, se obtiene con:

```bash
source activate.sh
python diagnose_observables.py --level L1 \
    --output outputs/observable_fisher_L1.json
```

El resumen versionado está en [`artifacts/observable_fisher_L1.json`](artifacts/observable_fisher_L1.json). El resultado archivado no equivale a la línea base actual: la desviación posterior oficial no garantiza por sí sola la accuracy del extractor de imágenes. Los documentos históricos de las líneas base de las semillas 3 y 5, con sus hashes, están en [`artifacts/historical_baselines/`](artifacts/historical_baselines/).

La bitácora completa está en [`docs/INFORME.md`](docs/INFORME.md), el informe consolidado de análisis y hallazgos en [`docs/INFORME_ANALISIS_Y_HALLAZGOS.md`](docs/INFORME_ANALISIS_Y_HALLAZGOS.md), el manual detallado de la implementación original en [`docs/SOLUTION_GUIDE.md`](docs/SOLUTION_GUIDE.md) y el plan revisado para competir en [`docs/ANALISIS_ESTRATEGIA_GANADORA.md`](docs/ANALISIS_ESTRATEGIA_GANADORA.md).

## Estructura

```text
automatic_alignment/
├── acquire.py              # ejecuta el plan y guarda imágenes + manifiesto
├── calibrate.py            # calibra el extractor usando el modelo público
├── design.py               # diseño experimental y análisis de identifiabilidad
├── diagnose_observables.py # Fisher de los conjuntos 3/5/12 de observables
├── fit.py                  # ajuste por modelo y ajuste directo
├── measure.py              # extracción de observables desde las imágenes
├── submit.py               # genera la submission JSON
├── validate.py             # validación exclusiva de semillas de práctica
├── check_env.py            # diagnóstico del entorno
├── run_pipeline.sh         # pipeline completo
├── scripts/setup.sh        # instala dependencias y repositorios externos
├── research/               # prototipos fuera del pipeline de producción
├── tests/                  # pruebas unitarias, integración y cumplimiento
├── reference/              # análisis Fisher oficiales L1–L3
├── artifacts/              # resultados y diagnósticos versionados
├── challenge/README.md     # copia local del enunciado oficial
└── docs/                   # informe, auditoría y estrategia revisada
```

Las imágenes brutas de los runs de práctica (297 MB) no se incluyen en Git: son datos generados y se reconstruen con `run_pipeline.sh`. Los artefactos finales sí están versionados.

## Dependencias externas

La solución utiliza dos repositorios oficiales:

1. [`christophys/MLM3_Challenges`](https://github.com/christophys/MLM3_Challenges), que expone `mlm3.column_oracle`.
2. [`ben-mengz/EDMORE`](https://github.com/ben-mengz/EDMORE), que proporciona `emtwin` y el TEM twin.

Por defecto se buscan como repositorios hermanos de este proyecto:

```text
workspace/
├── automatic_alignment/
├── MLM3_Challenges/
└── EDMORE/
```

También se pueden indicar mediante `MLM3_CHALLENGES` y `EDMORE`.

## Instalación

Requisitos: Python 3.12, [`uv`](https://docs.astral.sh/uv/) y Git.

```bash
cd /ruta/a/automatic_alignment
./scripts/setup.sh
```

El script clona las dependencias que falten, crea `.venv`, instala las versiones bloqueadas y ejecuta `check_env.py`.

Si los repositorios ya existen, el script los reutiliza. Para una instalación manual:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements-lock.txt
source activate.sh
python check_env.py
```

## Ejecución

### Pipeline local de práctica

```bash
source activate.sh
./run_pipeline.sh L1 3
```

El pipeline genera el diseño, adquiere 37 imágenes, extrae observables, calibra, ajusta y escribe:

```text
outputs/submission_L1_seed3.json
```

### Servidor oficial de evaluación

En otra terminal, desde el checkout de `MLM3_Challenges`:

```bash
export EDMORE=/ruta/a/EDMORE
python -m mlm3.column_oracle.server --level L1 --seed 3 --port 8790
```

Y en esta solución:

```bash
source activate.sh
./run_pipeline.sh L1 3 server
```

El backend `server` usa únicamente `mlm3.column_oracle.client.ColumnClient`; es el mismo camino utilizado durante la evaluación.

### Adquisición reanudable

```bash
python acquire.py \
  --plan outputs/design_L1_rich.json \
  --output outputs/run_L1_seed3 \
  --backend local \
  --seed 3
```

Una ejecución interrumpida puede reanudarse sin volver a adquirir las imágenes ya guardadas. Si cambia el plan, hay que usar `--overwrite`.

## Pruebas

```bash
source activate.sh
python -m pytest tests -q
```

La suite incluye diseño, adquisición, observables, ajuste, formato de submission,
diagnóstico Fisher y auditoría estática de cumplimiento. Las imágenes brutas no
se versionan; el smoke test de la semilla 3 se activa cuando existe
`outputs/run_L1_seed3`.

Además, el scorer oficial confirma la submission archivada:

```text
score 0.538  (accuracy 0.520, interval 0.565)
```

## Requisitos de limpieza

- El pipeline de producción nunca llama a `truth()`.
- `validate.py` restringe el acceso a la verdad a semillas de práctica `< 1000`; los prototipos de `research/` también pueden consultarla únicamente con ese fin y quedan fuera de la entrega.
- El manifest de adquisición registra comandos, exposición, binning, HT, corriente y número de adquisiciones.
- El extractor de imagen es análisis puro y no importa el oracle.
- La auditoría de reglas y las salvedades están en [`docs/AUDITORIA_REGLAS.md`](docs/AUDITORIA_REGLAS.md).

## Licencia y atribución

El código de esta solución se publica bajo [Apache License 2.0](LICENSE). El harness y los datos de referencia proceden de `MLM3_Challenges`; EDMORE y `emtwin` también se distribuyen bajo Apache-2.0.

El enunciado local del reto está en [`challenge/README.md`](challenge/README.md). `scripts/setup.sh` fija `MLM3_Challenges` en `7043f1dde98d5efa0c4d75bc4a541c51acc56750` y EDMORE en `82263a15a1d7be477c970e7fa24680b154ec2aea`. El checkout local usado para el diagnóstico tenía el commit EDMORE efectivo `6559860a193bcef9bdbfcf98dce2b82838ca4afa`; `check_env.py` reporta y verifica ambos estados.
