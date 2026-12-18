"""Figuras del README (en español) a partir de los artefactos de la solución.

Lee ``truth()`` de las semillas de práctica para puntuar la curva de
contracción, así que vive en ``research/`` y nunca forma parte de la entrega.

Entradas:
  outputs/run_L1_seed3/                          imágenes de la semilla 3
  submissions/titan-l1/results.json              research/deliverable_results.py
  submissions/titan-l1/members/                  miembros del ensemble por semilla
  submissions/titan-l1/data/profile_barrier.json research/profile_barrier.py
  submissions/titan-l1/data/basin_accuracy_seed3.json  research/basin_accuracy.py
  artifacts/observable_fisher_L1.json            diagnose_observables.py

Uso:
    python research/make_readme_figures.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))

import aggregate_candidates as ac  # noqa: E402
import deliverable_results as dr  # noqa: E402
import score_theta as st  # noqa: E402
from mlm3.column_oracle import ColumnOracle  # noqa: E402

SUB = ROOT / "submissions" / "titan-l1"
OUT = ROOT / "docs" / "figures"
RUN = ROOT / "outputs" / "run_L1_seed3"

BLUE, ORANGE, GREY, RED, GREEN = "#1f5fa8", "#e07b20", "#9a9a9a", "#c0392b", "#2e8b57"
SEED_COLORS = {3: BLUE, 777: ORANGE, 5: GREEN}

plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 160,
                     "savefig.bbox": "tight"})


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def short(name: str) -> str:
    return (name.replace("_mT_per_unit", "").replace("_lens", "")
            .replace("image_deflector", "deflector").replace("_deg", "")
            .replace("_mm", ""))


def crop(shot: str, half: int = 32) -> np.ndarray:
    a = np.load(RUN / "images" / f"{shot}.npy").astype(float)
    ys, xs = np.nonzero(a > 0.05 * a.max())
    cy, cx = int((ys.min() + ys.max()) / 2), int((xs.min() + xs.max()) / 2)
    return a[cy - half:cy + half, cx - half:cx + half]


def fig_imagenes() -> None:
    shots = [("L1-ref-013-a0", "proyectora 2 = 0,90"),
             ("L1-ref-000-a0", "nominal"),
             ("L1-ref-015-a0", "proyectora 2 = 1,03"),
             ("L1-ref-016-a0", "proyectora 2 = 1,10\n(periodo 2,9 px, cerca de Nyquist)"),
             ("L1-ref-004-a0", "difracción = 1,10"),
             ("L1-ref-009-a0", "proyectora 1 = 0,90")]
    fig, axes = plt.subplots(1, len(shots), figsize=(13, 2.7))
    for ax, (shot, label) in zip(axes, shots):
        ax.imshow(np.sqrt(crop(shot)), cmap="magma", interpolation="nearest")
        ax.set_title(label, fontsize=8.5)
        ax.set_xticks([]), ax.set_yticks([])
    fig.suptitle("Imágenes reales de la rejilla de 463 nm (recortes de 64×64 px, "
                 "binning 4): se mueve un elemento cada vez", fontsize=10)
    fig.savefig(OUT / "imagenes.png")
    plt.close(fig)


def fig_evolucion() -> None:
    # Cifras de la semilla 3 documentadas en docs/INFORME_ANALISIS_Y_HALLAZGOS.md
    # (§5.5, §6.12, §6.14, §6.22) y en results.json para la entrega.
    entrega = load(SUB / "results.json")["seeds"][0]["median_shrunk"]["accuracy"]
    pasos = [("filtro de flags\n(bug)", 0.1151, GREY),
             ("filtro retirado\n(§5.5)", 0.3288, GREY),
             ("documento\nensemble_12 (§6.12)", 0.4098, GREY),
             ("artefacto\narchivado", 0.5203, "#cccccc"),
             ("mediana de\n4 miembros (§6.14)", 0.5302, ORANGE),
             ("pipeline\nentregado", entrega, BLUE)]
    fig, ax = plt.subplots(figsize=(10, 3.4))
    x = np.arange(len(pasos))
    ax.bar(x, [p[1] for p in pasos], color=[p[2] for p in pasos])
    for xi, (_, v, _) in zip(x, pasos):
        ax.text(xi, v + 0.012, f"{v:.3f}", ha="center", fontsize=9)
    ax.axhline(0.3662, color=RED, ls="--", lw=1)
    ax.text(-0.45, 0.3662 + 0.012, "nominal 0,366", color=RED,
            ha="left", fontsize=8.5)
    ax.set_xticks(x, [p[0] for p in pasos], fontsize=8.5)
    ax.set_ylabel("accuracy (semilla 3)")
    ax.set_ylim(0, 0.62)
    ax.set_title("Cómo llegamos a 0,537 de accuracy en la semilla 3")
    fig.savefig(OUT / "evolucion_semilla3.png")
    plt.close(fig)


def fig_resultados(res: dict) -> None:
    seeds = [r["seed"] for r in res["seeds"]]
    rows = {"nominal": [], "median": [], "median_shrunk": []}
    for key in rows:
        rows[key] = [r[key]["total"] for r in res["seeds"]] + [res["mean_total"][key]]
    labels = [f"semilla {s}" for s in seeds] + ["media"]
    x = np.arange(len(labels))
    w = 0.27
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.bar(x - w, rows["nominal"], w, color=GREY, label="diseño nominal")
    ax.bar(x, rows["median"], w, color=ORANGE, label="mediana de 4 ajustes")
    ax.bar(x + w, rows["median_shrunk"], w, color=BLUE, label="+ contracción (entregado)")
    for xi, v in zip(x + w, rows["median_shrunk"]):
        ax.text(xi, v + 0.01, f"{v:.3f}", ha="center", fontsize=8.5)
    ax.set_xticks(x, labels)
    ax.set_ylabel("score oficial total")
    ax.set_ylim(0, 0.75)
    ax.legend(frameon=False, ncol=3, fontsize=8.5, loc="upper center")
    ax.set_title("Mismo protocolo congelado en las tres semillas de práctica")
    fig.savefig(OUT / "resultados_semillas.png")
    plt.close(fig)


def fig_miembros(res: dict) -> None:
    fig, ax = plt.subplots(figsize=(7, 3.4))
    for i, r in enumerate(res["seeds"]):
        acc = r["member_accuracy"]
        ax.scatter([i - 0.15] * len(acc), acc, color=GREY, s=40, zorder=3,
                   label="cada miembro" if i == 0 else None)
        ax.scatter(i + 0.05, r["median"]["accuracy"], marker="D", color=ORANGE,
                   s=70, zorder=3, label="mediana" if i == 0 else None)
        ax.scatter(i + 0.2, r["median_shrunk"]["accuracy"], marker="*",
                   color=BLUE, s=170, zorder=3,
                   label="mediana + contracción" if i == 0 else None)
        ax.scatter(i + 0.35, r["nominal"]["accuracy"], marker="_", color=RED,
                   s=300, lw=2.5, zorder=3, label="nominal" if i == 0 else None)
    ax.set_xticks(range(len(res["seeds"])),
                  [f"semilla {r['seed']}" for r in res["seeds"]])
    ax.set_ylabel("accuracy")
    ax.set_ylim(0, 0.65)
    ax.set_xlim(-0.6, len(res["seeds"]) - 0.3)
    ax.legend(frameon=False, fontsize=8.5, ncol=4, loc="upper center")
    ax.set_title("Combinar en vez de seleccionar: miembros, mediana y contracción")
    fig.savefig(OUT / "miembros_vs_mediana.png")
    plt.close(fig)


def fig_contraccion() -> None:
    targets = np.round(np.arange(0.3, 1.81, 0.05), 3)
    fig, ax = plt.subplots(figsize=(7, 3.4))
    curves = []
    for seed, paths in dr.MEMBERS.items():
        truth = ColumnOracle("L1", seed).truth()
        median = ac.aggregate([ac.load_candidate(ROOT / p) for p in paths])
        nominal = dict(median, theta=list(median["nominal"]))
        raw = st.score(median, truth, sigma=dr.FLOOR)["total"]
        curve = [st.score(median, truth, sigma=dr.FLOOR, shrink=t)["total"]
                 for t in targets]
        curves.append(curve)
        c = SEED_COLORS[seed]
        ax.plot(targets, curve, color=c, label=f"semilla {seed}")
        ax.axhline(st.score(nominal, truth, sigma=dr.FLOOR)["total"], color=c,
                   ls=":", lw=1)
        ax.scatter([targets[-1] + 0.08], [raw], color=c, marker="x")
    ax.plot(targets, np.mean(curves, axis=0), color="k", lw=2.2, label="media")
    ax.axvline(0.8, color=RED, ls="--", lw=1)
    ax.text(0.81, 0.62, "elegido: 0,8", color=RED, fontsize=8.5)
    ax.axvline(0.9546, color=GREY, ls="--", lw=1)
    ax.text(0.965, 0.25, "RMS del prior\n0,9546", color="#555", fontsize=8)
    ax.set_xlabel("objetivo de RMS del desplazamiento respecto al nominal (σ_p)   "
                  "× = sin contracción")
    ax.set_ylabel("score oficial total")
    ax.set_ylim(0.2, 0.66)
    ax.legend(frameon=False, fontsize=8.5, ncol=4, loc="lower center")
    ax.set_title("La contracción hacia el prior: meseta ancha (punteado = nominal)")
    fig.savefig(OUT / "contraccion.png")
    plt.close(fig)


def fig_coste_accuracy() -> None:
    d = load(SUB / "data" / "basin_accuracy_seed3.json")
    prior = [p for p in d["points"] if p["sample_index"] >= 0]
    refs = {p["label"]: p for p in d["points"] if p["sample_index"] < 0}
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.scatter([p["data_cost"] for p in prior], [p["accuracy"] for p in prior],
               s=14, color=GREY, label="128 muestras del prior")
    marks = [("archivado_accuracy_0_5203", "artefacto archivado", BLUE),
             ("nominal", "nominal", RED),
             ("clean_pre_v2_model", "ajuste pre-v2", ORANGE),
             ("current_v4_model", "ajuste v4 (bug)", "k")]
    for key, label, c in marks:
        p = refs[key]
        ax.scatter(p["data_cost"], p["accuracy"], s=80, color=c, marker="D", label=label)
    ax.axvline(114.188, color=GREEN, ls="--", lw=1)
    ax.text(130, 0.30, "verdad: 114\n(suelo de ruido)", color=GREEN, fontsize=8)
    rho = d["correlations"]["spearman_log_cost_vs_accuracy"]
    ax.set_xscale("log")
    ax.set_xlabel("coste de datos del objetivo directo (log)")
    ax.set_ylabel("accuracy (semilla 3)")
    ax.set_title(f"El coste no predice la accuracy (Spearman = {rho:.3f})")
    ax.legend(frameon=False, fontsize=8, loc="lower left", bbox_to_anchor=(0.12, 0.0))
    fig.savefig(OUT / "coste_vs_accuracy.png")
    plt.close(fig)


def fig_barrera() -> None:
    d = load(SUB / "data" / "profile_barrier.json")
    alpha = [r["alpha"] for r in d["rows"]]
    cost = [r["cost"] for r in d["rows"]]
    single = [sum(e["cost"] for e in r["worst_entries"]
                  if e["shot_id"] == "L1-ref-016-a0"
                  and e["observable"] == "log_magnification") for r in d["rows"]]
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.semilogy(alpha, cost, "o-", color=BLUE, label="coste total de datos")
    ax.semilogy(alpha, np.maximum(single, 1e-1), "s--", color=RED,
                label="una sola entrada: log M con proyectora 2 = 1,10")
    ax.set_xlabel("camino recto: mejor estimación (0) → verdad oculta (1)")
    ax.set_ylabel("coste (χ²/2)")
    ax.set_title("Una barrera de 54×, el 82 % en una sola imagen")
    ax.legend(frameon=False, fontsize=8.5, loc="lower center")
    fig.savefig(OUT / "barrera.png")
    plt.close(fig)


def fig_identificabilidad() -> None:
    a = load(ROOT / "artifacts" / "observable_fisher_L1.json")["analyses"]
    official = {r["parameter"]: r["ratio"] for r in a["official_12"]["rows"]}
    ours = {r["parameter"]: r["ratio"] for r in a["fit_full_official_noise"]["rows"]}
    names = sorted(ours, key=lambda n: ours[n])
    y = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(7, 5.2))
    ax.barh(y + 0.2, [official[n] for n in names], 0.4, color=GREY,
            label="12 observables ideales (referencia del organizador)")
    ax.barh(y - 0.2, [ours[n] for n in names], 0.4,
            color=[RED if ours[n] >= 0.1 else BLUE for n in names],
            label="nuestros 5 observables, ruido oficial")
    ax.axvline(0.1, color="k", ls="--", lw=1)
    ax.text(0.105, len(names) - 0.6, "well | coarse", fontsize=8.5)
    ax.set_xscale("log")
    ax.set_yticks(y, [short(n) for n in names], fontsize=8.5)
    ax.set_xlabel("CRB / σ del prior (log)")
    ax.set_title("Identificabilidad: 14 well y 4 coarse con lo que realmente medimos")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    fig.savefig(OUT / "identificabilidad.png")
    plt.close(fig)


def fig_errores(res: dict) -> None:
    names = list(res["seeds"][0]["error_over_prior_sigma"])
    mat = np.array([[r["error_over_prior_sigma"][n] for r in res["seeds"]]
                     for n in names])
    order = np.argsort(mat.mean(axis=1))
    fig, ax = plt.subplots(figsize=(5.2, 5.6))
    im = ax.imshow(mat[order], cmap="RdYlGn_r", vmin=0, vmax=2, aspect="auto")
    ax.set_yticks(range(len(names)), [short(names[i]) for i in order], fontsize=8.5)
    ax.set_xticks(range(len(res["seeds"])), [str(r["seed"]) for r in res["seeds"]])
    ax.set_xlabel("semilla de práctica")
    for i, row in enumerate(mat[order]):
        for j, v in enumerate(row):
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=ax, label="|error| / σ del prior (accuracy 0 por encima de 1)",
                 shrink=0.8)
    ax.set_title("Dónde falla la estimación entregada")
    fig.savefig(OUT / "errores_por_parametro.png")
    plt.close(fig)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    res = load(SUB / "results.json")
    fig_imagenes()
    fig_evolucion()
    fig_resultados(res)
    fig_miembros(res)
    fig_contraccion()
    fig_coste_accuracy()
    fig_barrera()
    fig_identificabilidad()
    fig_errores(res)
    print("figuras en", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
