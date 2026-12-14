# automatic_alignment

Solución reproducible para el reto oficial **Titan column, level 1: the projection system** de la *ML in Microscopy Hackathon 3* (Challenge 2.4).

- Reto oficial: [`christophys/MLM3_Challenges/titan_column_L1`](https://github.com/christophys/MLM3_Challenges/tree/main/titan_column_L1)
- Harness usado: [`mlm3.column_oracle`](https://github.com/christophys/MLM3_Challenges/tree/main/mlm3/column_oracle)
- Simulador físico: EDMORE / `emtwin` / TEM twin
- Nivel implementado: **L1**, 18 parámetros ocultos

Este repositorio contiene la solución migrada desde la implementación original de EDMORE (`challenges/column-reverse-engineering/ult_sol`) y adaptada al API oficial `mlm3.column_oracle`.

## Resultado

En la semilla de práctica **3**:

| Métrica | Resultado |
|---|---:|
| Accuracy | **0,5203** |
| Interval score | **0,565** |
| Score total | **0,538** |
| Baseline nominal | 0,4076 |
| Adquisiciones | 37 |

El resultado se reproduce con el scorer oficial:

```bash
source activate.sh
python -m mlm3.column_oracle.score artifacts/submission_L1_seed3.json
```

La submission entregada está en [`artifacts/submission_L1_seed3.json`](artifacts/submission_L1_seed3.json). Los documentos de ajuste, diseño, observables y análisis Fisher están en [`artifacts/`](artifacts/).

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

1. **Diseño de referencia oficial:** 37 configuraciones que reproducen el análisis Fisher/Cramér–Rao del organizador.
2. **Sin acceso a la verdad oculta durante la inferencia:** solo se usan la API pública, el diseño nominal y las imágenes adquiridas.
3. **Calibración del sesgo del extractor:** las imágenes del modelo público se procesan con el mismo `measure.py` que las imágenes reales.
4. **Ajuste en dos etapas:** un ajuste al modelo público más rápido y un ajuste directo del operador de medida.
5. **Incertidumbre honesta:** sigma declarado = máximo entre la curvatura posterior y `0.4 × sigma_prior`.

La bitácora completa está en [`docs/INFORME.md`](docs/INFORME.md), el manual detallado de la implementación original está en [`docs/SOLUTION_GUIDE.md`](docs/SOLUTION_GUIDE.md) y el análisis de Priorities para competir por el primer puesto está en [`docs/ANALISIS_ESTRATEGIA_GANADORA.md`](docs/ANALISIS_ESTRATEGIA_GANADORA.md).

## Estructura

```text
automatic_alignment/
├── acquire.py              # ejecuta el plan y guarda imágenes + manifiesto
├── calibrate.py            # calibra el extractor usando el modelo público
├── design.py               # diseño experimental y análisis de identifiabilidad
├── fit.py                  # ajuste por modelo y ajuste directo
├── measure.py              # extracción de observables desde las imágenes
├── submit.py               # genera la submission JSON
├── validate.py             # validación exclusiva de semillas de práctica
├── check_env.py            # diagnóstico del entorno
├── run_pipeline.sh         # pipeline completo
├── scripts/setup.sh        # instala dependencias y repositorios externos
├── tests/                  # 47 pruebas unitarias y de integración
├── reference/              # análisis Fisher oficiales L1–L3
├── artifacts/              # resultados reproducibles de la semilla 3
├── challenge/README.md     # copia local del enunciado oficial
└── docs/                   # informe técnico y guía de la solución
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

Resultado validado en el repositorio (las imágenes brutas no se versionan):

```text
46 passed, 1 skipped
```

La prueba omitida es el smoke test sobre las 37 imágenes de la semilla 3; pasa
cuando se ha generado `outputs/run_L1_seed3` con el pipeline.

Además, el scorer oficial confirma la submission incluida:

```text
score 0.538  (accuracy 0.520, interval 0.565)
```

## Requisitos de limpieza

- La inferencia nunca llama a `truth()`.
- `validate.py` es el único módulo que consulta la verdad y está restringido a semillas `< 1000`.
- El manifest de adquisición registra comandos, exposición, binning, HT, corriente y número de adquisiciones.
- El extractor de imagen es análisis puro y no importa el oracle.

## Licencia y atribución

El código de esta solución se publica bajo [Apache License 2.0](LICENSE). El harness y los datos de referencia proceden de `MLM3_Challenges`; EDMORE y `emtwin` también se distribuyen bajo Apache-2.0.

El enunciado local del reto está en [`challenge/README.md`](challenge/README.md). La versión verificada durante esta migración fue `MLM3_Challenges` commit `7043f1dde98d5efa0c4d75bc4a541c51acc56750`.
