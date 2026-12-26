"""Exercise real web upload and plot paths without a Streamlit server."""

import io
import tempfile
from types import SimpleNamespace
from unittest.mock import Mock
from zipfile import ZipFile

import pandas as pd
import pytest
from openpyxl import Workbook

from streamlit_app.sections import data, fitting, modes, results
from config import FILE_CONFIG


@pytest.fixture
def server_temp(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    return tmp_path


def upload(name, payload):
    return SimpleNamespace(name=name, getvalue=lambda: payload)


def workbook_bytes():
    wb = Workbook()
    ws = wb.active
    ws.append(["x", "y"])
    for x in range(1, 5):
        ws.append([x, 2 * x + 3])
    with io.BytesIO() as buf:
        wb.save(buf)
        return buf.getvalue()


@pytest.mark.parametrize(
    "name,payload",
    [
        ("data.csv", b"x,y\n1,5\n2,7\n3,9\n4,11\n"),
        ("data.txt", b"x\ty\n1\t5\n2\t7\n3\t9\n4\t11\n"),
        ("data.xlsx", None),
    ],
)
def test_upload_loads_real_data_and_removes_temporary_files(name, payload, server_temp):
    frame = data.load_uploaded_file(
        upload(name, payload if payload is not None else workbook_bytes())
    )
    assert frame is not None
    assert frame["x"].tolist() == [1, 2, 3, 4]
    assert frame["y"].tolist() == [5, 7, 9, 11]
    assert not list(server_temp.iterdir())


def test_invalid_upload_removes_temporary_files(server_temp, monkeypatch):
    error = Mock()
    monkeypatch.setattr(data.st, "error", error)
    assert data.load_uploaded_file(upload("bad.xlsx", b"not a workbook")) is None
    assert data.load_uploaded_file(upload("unsupported.zip", workbook_bytes())) is None
    assert error.call_count == 2
    assert not list(server_temp.iterdir())


def test_real_xlsx_upload_rejects_internal_xml_entity(server_temp, monkeypatch):
    # Tiny inert entity: assert parser rejection on the real workbook route.
    source = io.BytesIO(workbook_bytes())
    modified = io.BytesIO()
    with ZipFile(source) as original, ZipFile(modified, "w") as target:
        for entry in original.infolist():
            value = original.read(entry.filename)
            if entry.filename == "xl/worksheets/sheet1.xml":
                value = b'<!DOCTYPE worksheet [<!ENTITY example "1">]>' + value
            target.writestr(entry, value)
    error = Mock()
    monkeypatch.setattr(data.st, "error", error)
    assert data.load_uploaded_file(upload("invalid.xlsx", modified.getvalue())) is None
    error.assert_called_once()
    assert not list(server_temp.iterdir())


def test_same_name_new_content_has_new_identity(monkeypatch):
    first = upload("data.csv", b"first")
    second = upload("data.csv", b"second")
    assert data.uploaded_file_identity(first) != data.uploaded_file_identity(second)
    assert data.uploaded_file_identity(first) == data.uploaded_file_identity(first)
    monkeypatch.setattr(
        data.st,
        "session_state",
        {"view_data_df": "old", "view_data_file_id": "old", "untouched": 1},
    )
    data.clear_view_data_state("view_data")
    assert data.st.session_state == {"untouched": 1}


@pytest.mark.parametrize("mode", ["normal", "multiple", "checker", "total"])
def test_fitting_results_follow_primary_uploads(
    mode: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = upload("data.csv", b"x,y\n1,2\n")
    second = upload("data.csv", b"x,y\n1,3\n")
    state = {"untouched": 1}
    monkeypatch.setattr(modes.st, "session_state", state)

    modes._sync_fitting_uploads(mode, (first,))
    previous_results = [{"equation": "previous"}]
    state["results"] = previous_results
    state["normal_fit_equation"] = "linear"
    state["normal_fit_custom_formula"] = "a*x"
    state["normal_fit_parameter_names"] = ("a",)

    # A rerun of the same primary upload retains intentional loop history.
    modes._sync_fitting_uploads(mode, (upload("data.csv", first.getvalue()),))
    assert state["results"] is previous_results
    assert state["normal_fit_equation"] == "linear"

    modes._sync_fitting_uploads(mode, (second,))
    assert state["results"] == []
    assert "normal_fit_equation" not in state
    assert "normal_fit_custom_formula" not in state
    assert "normal_fit_parameter_names" not in state
    assert state["untouched"] == 1

    state["results"] = previous_results
    modes._sync_fitting_uploads(mode, ())
    assert state["results"] == []


def test_fitting_results_follow_order_and_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    first = upload("a.csv", b"first")
    second = upload("b.csv", b"second")
    state = {}
    monkeypatch.setattr(modes.st, "session_state", state)
    modes._sync_fitting_uploads("multiple", (first, second))
    state["results"] = [{"equation": "old"}]
    modes._sync_fitting_uploads("multiple", (second, first))
    assert state["results"] == []
    state["results"] = [{"equation": "old"}]
    modes._sync_fitting_uploads("checker", (second, first))
    assert state["results"] == []
    state["results"] = [{"equation": "old"}]
    modes._sync_fitting_uploads("view_data", ())
    assert state["results"] == []


def test_removing_upload_clears_previous_view_data(monkeypatch):
    state = {"view_data_df": "old", "view_data_file_id": "old", "other": 1}
    monkeypatch.setattr(modes.st, "session_state", state)
    monkeypatch.setattr(modes.st, "file_uploader", lambda *a, **k: None)
    monkeypatch.setattr(modes.st, "subheader", Mock())
    monkeypatch.setattr(modes.st, "caption", Mock())
    modes.mode_view_data([])
    assert state == {
        "other": 1,
        "results": [],
        "fitting_upload_context": ("view_data", ()),
    }


@pytest.mark.parametrize(
    "format,magic", [("png", b"\x89PNG"), ("jpg", b"\xff\xd8"), ("pdf", b"%PDF")]
)
def test_fit_keeps_plot_bytes_and_no_server_paths(
    format, magic, server_temp, monkeypatch
):
    monkeypatch.setitem(FILE_CONFIG, "plot_format", format)
    error = Mock()
    monkeypatch.setattr(fitting.st, "error", error)
    frame = pd.DataFrame(
        {"x": [1, 2, 3, 4, 5], "ux": [0.1] * 5, "y": [5, 7, 9, 11, 13], "uy": [0.2] * 5}
    )
    title = "test / scientific plot"
    result = fitting.perform_fit(frame, "x", "y", "linear_function_with_n", title)
    assert result is not None, error.call_args
    assert result["plot_bytes"].startswith(magic)
    assert result["plot_ext"] == f".{format}"
    assert result["plot_name"] == title
    assert "plot_path" not in result
    if format == "pdf":
        assert result["plot_preview"].startswith(b"\x89PNG")
    assert not list(server_temp.iterdir())
    assert "/" not in results._download_filename(title, result["plot_ext"])
    error.assert_not_called()
