"""Tests for the inverse problem: target construction, solver and submission."""
from __future__ import annotations

import json

import numpy as np
import pytest
from mlm3.column_oracle.identifiability import NominalModel

import calibrate
import design
import fit


# ------------------------------------------------------------------- fixtures


@pytest.fixture(scope="module")
def plan() -> dict:
    return design.build_plan("L1")


@pytest.fixture(scope="module")
def commands(plan) -> list[dict]:
    return [s["commands"] for s in plan["settings"][:6]]


@pytest.fixture(scope="module")
def ht(plan) -> list[float]:
    return [float(s["acquisitions"][0]["ht_offset_V"]) for s in plan["settings"][:6]]


@pytest.fixture()
def nominal() -> NominalModel:
    model = NominalModel("L1")
    model.set_params({})              # drop the maps cached at construction
    return model


# ------------------------------------------------------------------- parameters


def test_the_level_has_18_hidden_parameters(nominal):
    assert len(fit.parameter_names(nominal)) == 18


def test_prior_box_spans_two_and_a_half_sigma(nominal):
    names = fit.parameter_names(nominal)
    nom, sig, lo, hi = fit.prior_box(nominal, names)
    assert np.allclose(lo, nom - 2.5 * sig)
    assert np.allclose(hi, nom + 2.5 * sig)
    assert np.all(sig > 0)


# ----------------------------------------------------------------------- model


def test_model_vector_is_the_public_observables(nominal, commands, ht):
    vector = fit.model_vector(nominal, commands, ht)
    assert vector.shape == (len(commands), len(fit.OBSERVABLES))

    fresh = NominalModel("L1")
    fresh.set_params({})
    calibrate.apply_commands(fresh, commands[0])
    fresh.specimen_in = True
    fresh.ht_offset_V = ht[0]
    full, _ = fresh.observables()
    cols = [fit.MODEL_INDEX[o] for o in fit.OBSERVABLES]
    expected = np.array([full[c] * fit.MODEL_SCALE.get(o, 1.0)
                         for c, o in zip(cols, fit.OBSERVABLES)])
    assert np.allclose(vector[0], expected)


def test_measured_vector_reads_every_observable():
    observables = {"shots": [
        {"beam_cam_m": [1e-6, -2e-6], "log_magnification": 3.0,
         "beam_radius_m": 4.0e-5, "angle_deg": -13.0},
        {"beam_cam_m": None, "log_magnification": None},
        {"log_magnification": 2.5, "beam_radius_m": 0.0},
    ]}
    out = fit.measured_vector(observables)
    assert out.shape == (3, len(fit.OBSERVABLES))
    assert np.allclose(out[0], [1e-6, -2e-6, 3.0, np.log(4.0e-5), -13.0])
    assert np.isnan(out[1]).all()
    assert np.isnan(out[2, :2]).all() and out[2, 2] == 2.5
    assert np.isnan(out[2, 3])          # log of a zero radius is not usable


def test_simulated_vector_aligns_by_shot_id():
    calibration = {"settings": [
        {"shot_id": "b", "simulated": {"beam_cam_m": [1e-6, 2e-6],
                                       "log_magnification": 4.0,
                                       "envelope_radius_m": 2e-5,
                                       "angle_deg": 1.5}},
        {"shot_id": "a", "simulated": None},
    ]}
    out = fit.simulated_vector(calibration, ["a", "b"], (2, len(fit.OBSERVABLES)))
    assert np.isnan(out[0]).all()
    assert np.allclose(out[1], [1e-6, 2e-6, 4.0, np.log(2e-5), 1.5])


def test_build_target_cancels_the_measurement_bias():
    raw = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    sim = np.array([[0.1, 0.1, 0.1], [np.nan, np.nan, np.nan]])
    model = np.array([[10.0, 20.0, 30.0], [40.0, 50.0, 60.0]])
    target, mask = fit.build_target(raw, sim, model)
    # calibrated row: raw - sim + model, the operator cancels to first order
    assert np.allclose(target[0], raw[0] - sim[0] + model[0])
    # uncalibrated row: dropped.  Falling back to the raw measurement would
    # feed the extractor's bias (34 sigma in log M) into the residual.
    assert np.isnan(target[1]).all() and not mask[1].any()
    assert mask[0].all()


def test_build_target_masks_missing_measurements():
    raw = np.array([[1.0, 2.0, np.nan]])
    target, mask = fit.build_target(raw, None, raw)
    assert not mask[0, 2] and mask[0, :2].all()


# ----------------------------------------------------------------------- solver


def test_solve_reduces_the_cost(nominal, commands, ht):
    names = fit.parameter_names(nominal)
    nom, sig, lo, hi = fit.prior_box(nominal, names)
    sigma = np.broadcast_to(np.array(fit.SIGMA, dtype=float),
                          (len(commands), len(fit.OBSERVABLES))).copy()

    clean = fit.model_vector(nominal, commands, ht)
    target = clean.copy()
    target[0, 2] += 10 * fit.SIGMA[2]           # an obvious discrepancy in log M
    mask = np.ones_like(target, dtype=bool)
    initial = 0.5 * float(np.sum(((clean - target) / sigma) ** 2))

    start = fit.solve(target, mask, nominal, commands, ht, names, nom, sig, lo, hi,
                      sigma, nom, betas=(1.0,), max_iter=4, quiet=True)
    assert start["cost"] < initial
    end = fit.solve(target, mask, nominal, commands, ht, names, nom, sig, lo, hi,
                    sigma, start["theta"], betas=(1.0,), max_iter=4, quiet=True)
    assert end["cost"] <= start["cost"]
    assert np.all(end["theta"] >= lo) and np.all(end["theta"] <= hi)


def test_posterior_sigma_is_below_the_prior(nominal, plan):
    commands = [s["commands"] for s in plan["settings"]]
    ht = [float(s["acquisitions"][0]["ht_offset_V"]) for s in plan["settings"]]
    names = fit.parameter_names(nominal)
    nom, sig, lo, hi = fit.prior_box(nominal, names)
    sigma = np.broadcast_to(np.array(fit.SIGMA, dtype=float),
                          (len(commands), len(fit.OBSERVABLES))).copy()
    target = fit.model_vector(nominal, commands, ht)
    mask = np.ones_like(target, dtype=bool)

    unc = fit.posterior_sigma(target, mask, nominal, commands, ht, names,
                              nom, sig, lo, hi, sigma, nom)
    assert unc.shape == (18,)
    assert np.all(unc > 0)
    assert np.all(unc < sig)          # the images constrain every parameter


# ------------------------------------------------------------------- submission


def test_submission_writes_the_scorer_format(tmp_path):
    document = {
        "level": "L1", "seed": 3, "acquisitions": 37,
        "parameters": ["diffraction_lens.gain", "image_deflector_lower.z_mm"],
        "theta": [1.004, 992.0],
        "prior_sigma": [0.05, 2.0],
        "posterior_sigma": [0.001, 0.05],
    }
    path = tmp_path / "submission.json"
    out = fit.submission(document, path, team="t", floor=0.1,
                         identifiability={"diffraction_lens.gain": "well"})
    assert json.loads(path.read_text()) == out
    assert out["level"] == "L1" and out["seed"] == 3
    assert out["acquisitions"] == 37
    # max(posterior, floor * prior): 0.005 and 0.2
    assert out["estimates"]["diffraction_lens"]["gain"] == pytest.approx(
        [1.004, 0.005])
    assert out["estimates"]["image_deflector_lower"]["z_mm"] == pytest.approx(
        [992.0, 0.2])
    assert out["identifiability"] == {"diffraction_lens.gain": "well"}


def test_direct_cost_penalises_a_mismatched_simulation():
    raw = np.zeros((4, len(fit.OBSERVABLES)))
    sigma = np.broadcast_to(np.array(fit.SIGMA, dtype=float), raw.shape)
    usable = np.isfinite(raw)
    zero = np.zeros(18)

    same, total, n = fit.direct_cost(raw.copy(), raw, sigma, usable, zero)
    assert same == 0.0 and total == 0.0 and n == raw.size

    far = raw.copy()
    far[0, 0] += 10 * fit.SIGMA[0]
    worse, _, _ = fit.direct_cost(far, raw, sigma, usable, zero)
    assert worse == pytest.approx(0.5 * 100)        # (10 sigma)^2 / 2

    missing = far.copy()
    missing[1, 2] = np.nan                          # simulation produced nothing
    _, _, n2 = fit.direct_cost(missing, raw, sigma, usable, zero)
    assert n2 == raw.size - 1                       # dropped, never zero-filled

    _, with_prior, _ = fit.direct_cost(raw, raw, sigma, usable, np.ones(18))
    assert with_prior == pytest.approx(0.5 * 18)    # the prior as extra rows


def test_submission_derives_the_identifiability_map(tmp_path):
    document = {
        "level": "L1", "seed": 3, "acquisitions": 37,
        "parameters": ["diffraction_lens.gain"], "theta": [1.0],
        "prior_sigma": [0.05], "posterior_sigma": [0.001],
    }
    out = fit.submission(document, tmp_path / "s.json")
    assert len(out["identifiability"]) == 18
    assert set(out["identifiability"].values()) == {"well"}
