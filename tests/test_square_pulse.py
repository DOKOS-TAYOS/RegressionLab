"""Regression tests for the square-pulse model and its initial estimator."""

import numpy as np
import pandas as pd
import pytest

from fitting.estimators import estimate_square_pulse_parameters
from fitting.functions.special import fit_square_pulse_function
from fitting.fitting_utils import get_fitting_function
from utils import FittingError


def _data(x: np.ndarray, y: np.ndarray, scale: float = 1.0) -> pd.DataFrame:
    return pd.DataFrame({"x": x * scale, "y": y, "ux": 1e-4 * scale, "uy": 0.05})


def _reported_pulse() -> tuple[np.ndarray, np.ndarray]:
    # Exact data from GitHub issue #61.
    rng = np.random.default_rng(0)
    x = np.linspace(0, 10, 201)
    y = np.where(np.abs(x - 5) <= 1, 2.0, 0.0) + rng.normal(0, 0.05, x.size)
    return x, y


@pytest.mark.parametrize("scale", [1e-9, 1e-3, 1e3, 1e9])
def test_reported_pulse_is_unit_invariant(scale: float) -> None:
    x, y = _reported_pulse()
    fit = get_fitting_function("square_pulse_function")
    assert fit is not None
    text_ref, y_ref, _, ref = fit(_data(x, y), "x", "y")
    text, y_fitted, _, info = fit(_data(x, y, scale), "x", "y")
    assert ref is not None and info is not None
    factors = np.array([1.0, scale, scale])
    np.testing.assert_allclose(info["params"] / factors, ref["params"], rtol=1e-6)
    np.testing.assert_allclose(ref["params"], [2, 5, 2], rtol=0.03)
    np.testing.assert_allclose(y_fitted, y_ref, atol=1e-6)
    r2_ref = float(
        next(line[3:] for line in text_ref.splitlines() if line.startswith("R²="))
    )
    r2 = float(next(line[3:] for line in text.splitlines() if line.startswith("R²=")))
    assert r2_ref > 0.995 and r2 == pytest.approx(r2_ref, abs=1e-6)

    # The entire covariance transforms into the input units, not only its diagonal.
    cov = np.asarray(info["cov"])
    assert np.all(np.isfinite(cov)) and np.all(np.diag(cov) > 0)
    np.testing.assert_allclose(
        cov / np.outer(factors, factors), ref["cov"], rtol=1e-5, atol=1e-9
    )

    # Prediction must use the training spacing, not the spacing of a query grid.
    query = np.array([3.95, 4.1, 5.0, 6.03, 7.0])
    expected = ref["fit_func"](query, *ref["params"])
    np.testing.assert_allclose(
        info["fit_func"](query * scale, *info["params"]), expected, atol=1e-6
    )
    for point, predicted in zip(query, expected):
        assert info["fit_func"](point * scale, *info["params"]) == pytest.approx(
            predicted, abs=1e-6
        )


def test_estimator_centers_flat_topped_pulse() -> None:
    # Example from docs/api/estimators.md, also independent of row ordering.
    x = np.linspace(0, 10, 100)
    y = np.where((x >= 4) & (x <= 6), 5.0, 0.0)
    for scale in [1.0, 1e-3, 1e3]:
        a, t0, w = estimate_square_pulse_parameters(x[::-1] * scale, y[::-1])
        assert a == pytest.approx(5.0)
        assert t0 == pytest.approx(5.0 * scale)
        assert w == pytest.approx(np.ptp(x[y > 0]) * scale)


def test_estimator_single_distinct_elevated_x() -> None:
    x = np.array([0.0, 2.0, 2.0, 5.0, 10.0])
    y = np.array([0.0, 5.0, 5.0, 0.0, 0.0])
    for scale in [1.0, 1e-3, 1e3]:
        assert estimate_square_pulse_parameters(x * scale, y) == pytest.approx(
            (5.0, 2.0 * scale, 2.0 * scale)
        )


def test_irregular_sampling_and_duplicate_coordinates() -> None:
    rng = np.random.default_rng(21)
    x = np.linspace(-2, 3, 121) + rng.uniform(-0.01, 0.01, 121)
    x = np.concatenate((x, x[20:45]))
    x = rng.permutation(x)
    spacing = np.median(np.diff(np.unique(x)))
    # A narrow, but resolved, pulse on an irregular grid.
    a, center, width = 3.0, 0.3, 0.25
    k = 2.5 / spacing
    y = (
        a
        / 2
        * (
            np.tanh(k * (x - center + width / 2))
            - np.tanh(k * (x - center - width / 2))
        )
    )
    y += rng.normal(0, 0.01, x.size)
    for scale in [1.0, 1e-3, 1e3]:
        _, y_fitted, _, info = fit_square_pulse_function(_data(x, y, scale), "x", "y")
        assert info is not None
        np.testing.assert_allclose(
            info["params"], [a, center * scale, width * scale], rtol=0.035
        )
        assert np.sqrt(np.mean((y_fitted - y) ** 2)) < 0.02


@pytest.mark.parametrize("scale", [1e-3, 1.0, 1e3])
def test_overrides_stay_in_input_units(scale: float) -> None:
    x, y = _reported_pulse()
    # Restrict the center below its unconstrained optimum, so the bound is active.
    _, _, _, info = fit_square_pulse_function(
        _data(x, y, scale),
        "x",
        "y",
        initial_guess_override=[2.0, 4.8 * scale, 2.0 * scale],
        bounds_override=(
            [None, 4.7 * scale, 1.5 * scale],
            [None, 4.85 * scale, 2.5 * scale],
        ),
    )
    assert info is not None
    assert info["params"][1] == pytest.approx(4.85 * scale, rel=1e-6)
    assert 1.5 * scale <= info["params"][2] <= 2.5 * scale


def test_constant_x_rejected() -> None:
    with pytest.raises(FittingError, match="nonzero x range"):
        fit_square_pulse_function(_data(np.ones(5), np.arange(5.0)), "x", "y")


def test_nonfinite_y_rejected_before_estimation() -> None:
    x, y = _reported_pulse()
    y[0] = np.nan
    with pytest.raises(FittingError, match="finite y values"):
        fit_square_pulse_function(_data(x, y), "x", "y")
