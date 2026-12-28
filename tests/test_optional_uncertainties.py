"""Regression coverage for optional measurement uncertainties (issue #58)."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from fitting import get_fitting_function
from i18n import initialize_i18n, t
from loaders import load_data
from streamlit_app.sections.data import load_uploaded_file
from streamlit_app.sections.fitting import perform_fit
from utils import FittingError


@pytest.fixture
def data():
    return pd.DataFrame(
        {"x": [0.0, 1.0, 2.0, 3.0, 4.0], "y": [1.1, 3.2, 4.7, 7.3, 8.9]}
    )


@pytest.mark.parametrize("mode", ["missing", "zero", "weighted"])
def test_parameter_covariance_and_statistics(data, mode):
    x, y = data["x"].to_numpy(), data["y"].to_numpy()
    design = np.column_stack((np.ones_like(x), x))
    if mode == "weighted":
        sigma = np.array([0.1, 0.3, 0.2, 0.5, 0.2])
        data["uy"] = sigma
        weights = np.diag(1 / sigma**2)
    else:
        if mode == "zero":
            data["uy"] = 0.0
        weights = np.eye(len(x))
    cov = np.linalg.inv(design.T @ weights @ design)
    expected = cov @ design.T @ weights @ y
    residual = y - design @ expected
    if mode != "weighted":
        cov *= (residual @ residual) / (len(x) - 2)

    text, fitted, _, info = get_fitting_function("linear_function_with_n")(
        data, "x", "y"
    )
    np.testing.assert_allclose(fitted, design @ expected, rtol=1e-6)
    np.testing.assert_allclose(info["cov"], cov, rtol=1e-5, atol=1e-8)
    if mode == "weighted":
        assert t("stats.chi_squared", value=t("stats.not_available")) not in text
    else:
        for key in ("chi_squared", "reduced_chi_squared"):
            assert t(f"stats.{key}", value=t("stats.not_available")) in text
    assert "R²=" in text
    assert t("stats.dof", value=3) in text


@pytest.mark.parametrize("language", ["en", "es", "de"])
def test_localized_validation_messages(data, language):
    initialize_i18n(language)
    try:
        fit = get_fitting_function("linear_function_with_n")
        with pytest.raises(FittingError) as exc:
            fit(data, "x", "missing_y")
        assert "missing_y" in str(exc.value)
        assert "error.data_validation_failed" not in str(exc.value)
        data["uy"] = [0.0, 1.0, 1.0, 1.0, 1.0]
        with pytest.raises(FittingError) as exc:
            fit(data, "x", "y")
        assert t("error.mixed_zero_uncertainties", column="uy") in str(exc.value)
    finally:
        initialize_i18n()


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_desktop_and_streamlit_without_uncertainties(tmp_path, data, extension):
    path = tmp_path / f"data.{extension}"
    if extension == "csv":
        data.to_csv(path, index=False)
    else:
        data.to_excel(path, index=False)
    loaded = load_data(str(path), extension)
    text, *_ = get_fitting_function("linear_function_with_n")(loaded, "x", "y")
    assert t("stats.chi_squared", value=t("stats.not_available")) in text

    uploaded = SimpleNamespace(name=path.name, getvalue=path.read_bytes)
    result = perform_fit(
        load_uploaded_file(uploaded),
        "x",
        "y",
        "linear_function_with_n",
        "No uncertainties",
    )
    assert result is not None
    assert result["plot_bytes"]
    assert (
        t("stats.chi_squared", value=t("stats.not_available")) in result["parameters"]
    )
