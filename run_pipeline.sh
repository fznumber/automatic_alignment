#!/usr/bin/env bash
# Pipeline completo del reto "reverse engineering of the microscope column".
#
#   ./run_pipeline.sh [NIVEL] [SEMILLA] [BACKEND]
#
#   NIVEL    L1 (por defecto), L2 o L3
#   SEMILLA  semilla de practica (por defecto 3); con BACKEND=server la
#            semilla la pone el servidor de evaluacion y se lee de su
#            llamada publica info()
#   BACKEND  local (por defecto) o server
#
# Todo lo que se escribe va a outputs/.  Ninguno de los pasos de la cadena de
# produccion lee la verdad oculta: solo validate.py (semillas de practica) y
# los prototipos de research/ lo hacen, y nunca forman parte de la entrega.
set -euo pipefail

LEVEL=${1:-L1}
SEED=${2:-3}
BACKEND=${3:-local}
OUT=outputs
HOST=${MLM3_HOST:-127.0.0.1}
PORT=${MLM3_PORT:-8790}

if [ ! -f .venv/bin/python ]; then
    echo "Falta el entorno: ejecuta './scripts/setup.sh'" >&2
    exit 1
fi
# shellcheck disable=SC1091
source activate.sh

echo "== 1/6 diseño experimental (37 configuraciones, CRB del organizador)"
python design.py --level "${LEVEL}" --fisher

if [ "${BACKEND}" = "server" ]; then
    # La semilla secreta no la conoce la solucion: la publica el servidor en
    # info().  Sin esta lectura, los nombres de fichero y el JSON de entrega
    # quedarian etiquetados con la semilla equivocada.
    SEED=$(python acquire.py --plan "${OUT}/design_${LEVEL}_rich.json" \
        --backend server --host "${HOST}" --port "${PORT}" --print-identity)
    echo "Servidor de evaluacion: nivel ${LEVEL}, semilla ${SEED}"
fi

RUN="${OUT}/run_${LEVEL}_seed${SEED}"

echo "== 2/6 adquisición"
if [ "${BACKEND}" = "server" ]; then
    python acquire.py --plan "${OUT}/design_${LEVEL}_rich.json" \
        --output "${RUN}" --backend server --host "${HOST}" --port "${PORT}"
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
