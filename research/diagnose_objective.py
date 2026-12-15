"""Diagnóstico del objetivo: dónde se pierde la accuracy.

SCRIPT DE INVESTIGACIÓN — no forma parte del pipeline de producción ni de la
entrega.  Solo usa semillas de práctica (seed < 1000), para las que el reto
oficial expone ``truth()``.

Idea
----
Con la misma adquisición (mismos observables, mismo digest) se puede evaluar el
coste de la etapa directa en varios puntos ``theta``:

* ``nominal``    : el diseño nominal;
* ``archivado``  : el ``theta`` de ``artifacts/fit_L1_seed3_best.json``, que
                   puntuó 0.538 (accuracy 0.5203) con esos mismos observables;
* ``limpio``     : el ``theta`` que produce hoy el pipeline actual.

Si el punto archivado tiene un coste de datos mucho menor que el actual, la
información está en los datos y el fallo es del **solver** (no de los
observables, ni del número de adquisiciones, ni de la landscape).

Uso
---
    source activate.sh
    python research/diagnose_objective.py
    python research/diagnose_objective.py --seeds 1        # más rápido
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import calibrate          # noqa: E402
import fit                # noqa: E402

DEFAULT_RUN = ROOT / "outputs" / "run_L1_seed3"
DEFAULT_OBS = ROOT / "outputs" / "observables_L1_seed3.json"


def evaluate(theta: np.ndarray, run_dir: Path, obs_path: Path,
             seeds: tuple[int, ...], names: list[str], nom: np.ndarray,
             sig: np.ndarray, raw: np.ndarray, sigma: np.ndarray,
             usable: np.ndarray) -> dict:
    """Coste de la etapa directa en un punto, con la calibración simulada ahí."""
    params = {p: float(v) for p, v in zip(names, theta)}
    started = time.perf_counter()
    calib = calibrate.calibrate(run_dir, seeds=seeds, quiet=True, params=params)
    manifest = json.loads((run_dir / "manifest.json").read_text())
    shot_ids = [r["shot_id"] for r in manifest["images"]]
    sim = fit.simulated_vector(calib, shot_ids, raw.shape)
    u = (theta - nom) / sig
    data, total, n = fit.direct_cost(sim, raw, sigma, usable, u)
    resid = np.where(np.isfinite(sim), (sim - raw) / sigma, np.nan)
    per_observable = []
    for j, name in enumerate(fit.OBSERVABLES):
        column = resid[:, j]
        column = column[np.isfinite(column)]
        per_observable.append((name, float(np.median(np.abs(column))) if column.size else float("nan")))
    return {"data": data, "total": total, "n": n,
            "seconds": time.perf_counter() - started, "per_observable": per_observable}


def _load_theta(path: Path) -> np.ndarray | None:
    if not path.exists():
        return None
    document = json.loads(path.read_text())
    return np.array(document["theta"], dtype=float)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=DEFAULT_RUN)
    parser.add_argument("--observables", type=Path, default=DEFAULT_OBS)
    parser.add_argument("--seeds", type=int, default=1,
                        help="semillas de calibración simulada (1 = rápido)")
    parser.add_argument("--obs-set", choices=sorted(fit.OBSERVABLE_SETS), default="full")
    parser.add_argument("--json", type=Path, default=None,
                        help="write the measured costs to this JSON file")
    parser.add_argument("--cases", default="all",
                        help="comma separated subset: nominal, archived, clean")
    args = parser.parse_args(argv)

    fit.set_observables(args.obs_set)
    seeds = calibrate.DEFAULT_SEEDS[: max(1, args.seeds)]

    raw = fit.measured_vector(json.loads(args.observables.read_text()))
    sigma = np.broadcast_to(np.array(fit.SIGMA, dtype=float), raw.shape).copy()
    usable = np.isfinite(raw)

    model = fit.NominalModel("L1")
    model.set_params({})
    names = fit.parameter_names(model)
    nom, sig, lo, hi = fit.prior_box(model, names)

    cases: list[tuple[str, np.ndarray | None]] = [
        ("nominal", nom.copy()),
        ("archivado (accuracy 0.5203)",
         _load_theta(ROOT / "artifacts" / "fit_L1_seed3_best.json")),
        ("baseline limpia actual",
         _load_theta(ROOT / "artifacts" / "clean_baseline_L1_seed3_model.json")),
    ]
    wanted = {c.strip() for c in args.cases.split(",")} if args.cases != "all" else None
    if wanted is not None:
        keys = {"nominal": 0, "archived": 1, "clean": 2}
        cases = [case for i, case in enumerate(cases) if str(i) in wanted or
                 next((name for name, index in keys.items() if index == i), "") in wanted]

    summary: dict[str, dict] = {}
    for label, theta in cases:
        if theta is None:
            print(f"\n=== {label} ===  (artefacto no disponible, se omite)", flush=True)
            continue
        print(f"\n=== {label} ===  (simulando 37 imágenes con el modelo público, "
              f"~35 s ...)", flush=True)
        result = evaluate(np.clip(theta, lo, hi), args.run, args.observables, seeds,
                          names, nom, sig, raw, sigma, usable)
        summary[label] = {"data_cost": result["data"], "total_cost": result["total"],
                          "n_entries": result["n"], "seconds": result["seconds"],
                          "per_observable": dict(result["per_observable"])}
        print(f"\n=== {label} ===  ({result['seconds']:.0f} s, semillas {seeds})")
        print(f"  coste de datos = {result['data']:.6g}   (entradas usadas: {result['n']})")
        print(f"  coste total    = {result['total']:.6g}")
        print("  |residuo| mediana por observable (unidades de sigma):")
        for name, value in result["per_observable"]:
            print(f"      {name:22s} {value:10.4g}")

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
        print(f"\nCostes guardados en {args.json}")

    print("\nInterpretacion: si el punto archivado domina claramente al actual con "
          "los mismos datos,\nel fallo esta en el solver (o en el punto de partida), "
          "no en la informacion.")


if __name__ == "__main__":
    main()
