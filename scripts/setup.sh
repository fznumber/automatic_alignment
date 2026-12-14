#!/usr/bin/env bash
# Prepare the isolated Python environment and the two external repositories.
set -euo pipefail

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKSPACE_DIR="$(cd "${SOLUTION_DIR}/.." && pwd)"
MLM3_URL="https://github.com/christophys/MLM3_Challenges.git"
EDMORE_URL="https://github.com/ben-mengz/EDMORE.git"

command -v uv >/dev/null 2>&1 || {
    echo "Se requiere uv: https://docs.astral.sh/uv/" >&2
    exit 1
}

if [[ -z "${MLM3_CHALLENGES:-}" ]]; then
    MLM3_CHALLENGES="${WORKSPACE_DIR}/MLM3_Challenges"
fi
if [[ ! -f "${MLM3_CHALLENGES}/mlm3/column_oracle/twin.py" ]]; then
    echo "Clonando harness oficial en ${MLM3_CHALLENGES}"
    git clone --depth 1 "${MLM3_URL}" "${MLM3_CHALLENGES}"
fi

if [[ -z "${EDMORE:-}" ]]; then
    EDMORE="${WORKSPACE_DIR}/EDMORE"
fi
if [[ ! -f "${EDMORE}/vendor/emtwin/edmore_emtwin.py" ]]; then
    echo "Clonando EDMORE en ${EDMORE}"
    git clone --depth 1 "${EDMORE_URL}" "${EDMORE}"
fi

cd "${SOLUTION_DIR}"
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements-lock.txt

# shellcheck disable=SC1091
source activate.sh
python check_env.py

echo
echo "Entorno listo. Ejecuta el pipeline con:"
echo "  ./run_pipeline.sh L1 3"
