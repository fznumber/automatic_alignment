#!/usr/bin/env bash
# Pipeline completo del reto "reverse engineering of the microscope column".
#
#   ./run_pipeline.sh [NIVEL] [SEMILLA] [BACKEND]
#
#   NIVEL    L1 (por defecto), L2 o L3
#   SEMILLA  semilla de practica (por defecto 3); con BACKEND=server la
#            semilla la pone el servidor de evaluacion
#   BACKEND  local (por defecto) o server
#
# Todo lo que se escribe va a outputs/.  Ninguno de los pasos de la cadena de
# produccion lee la verdad oculta: el unico fichero que la lee es
# validate.py, y solo para semillas de practica.
set -euo pipefail

LEVEL=${1:-L1}
SEED=${2:-3}
BACKEND=${3:-local}
OUT=outputs

if [ ! -f .venv/bin/python ]; then
    echo "Falta el entorno: ejecuta './scripts/setup.sh'" >&2
    exit 1
fi
# shellcheck disable=SC1091
source activate.sh

RUN="${OUT}/run_${LEVEL}_seed${SEED}"

echo "== 1/6 diseño experimental (37 configuraciones, CRB del organizador)"
python design.py --level "${LEVEL}" --fisher

echo "== 2/6 adquisición"
if [ "${BACKEND}" = "server" ]; then
    python acquire.py --plan "${OUT}/design_${LEVEL}_rich.json" \
        --output "${RUN}" --backend server --host 127.0.0.1 --port 8790
else
    python acquire.py --plan "${OUT}/design_${LEVEL}_rich.json" \
        --output "${RUN}" --seed "${SEED}"
fi

echo "== 3/6 observables (solo análisis de las imágenes)"
python measure.py --run "${RUN}" --output "${OUT}/observables_${LEVEL}_seed${SEED}.json"

echo "== 4/6 ajuste por modelo (3 observables 'core'): theta-hat"
python fit.py --run "${RUN}" --obs core --iterations 4 --seeds 1 \
    --output "${OUT}/fit_core_${LEVEL}_seed${SEED}.json"

echo "== 5/6 ajuste directo del operador de medida (5 observables)"
python fit.py --run "${RUN}" --direct \
    --start "${OUT}/fit_core_${LEVEL}_seed${SEED}.json" \
    --iterations 6 --seeds 3 --workers 12 \
    --output "${OUT}/direct_${LEVEL}_seed${SEED}.json"

echo "== 6/6 envío"
python submit.py "${OUT}/direct_${LEVEL}_seed${SEED}.json" \
    --out "${OUT}/submission_${LEVEL}_seed${SEED}.json" --floor 0.4

echo
echo "Listo: ${OUT}/submission_${LEVEL}_seed${SEED}.json"
