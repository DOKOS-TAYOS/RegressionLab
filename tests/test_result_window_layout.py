"""Regression coverage for result-window action visibility (issue #59)."""

import sys
import tkinter as tk

import numpy as np
import pytest
from matplotlib.figure import Figure
from PIL import Image

from config import UI_STYLE, configure_ttk_styles
from frontend.ui_dialogs.result import (
    _actions_fit_in_row,
    _result_window_size,
    create_result_window,
)


def test_large_result_is_bounded_by_screen():
    assert _result_window_size(2200, 1600, 1024, 768) == (921, 652)
    assert _result_window_size(600, 400, 1920, 1080) == (600, 400)


def test_actions_reflow_at_requested_width():
    assert _actions_fit_in_row(400, [160, 160], 10)
    assert not _actions_fit_in_row(300, [160, 160], 10)


@pytest.fixture
def root():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")
    root.withdraw()
    try:
        yield root
    finally:
        root.destroy()


@pytest.mark.parametrize("interactive", [False, True])
def test_actions_visible_when_result_is_larger_than_window(
    root, tmp_path, monkeypatch, interactive
):
    monkeypatch.setitem(UI_STYLE, "font_size", 22)
    monkeypatch.setitem(UI_STYLE, "font_size_large", 27)
    root.tk.call("tk", "scaling", 2.0)
    configure_ttk_styles(root)
    path = tmp_path / "plot.png"
    Image.new("RGB", (1100, 850), "white").save(path)
    figure = None
    if interactive:
        figure = Figure(figsize=(10, 8))
        axes = figure.add_subplot(projection="3d")
        axes.plot([0, 1], [1, 0], [1, 2])

    win = create_result_window(
        "Fit",
        "\n".join(["a = 1.234 ± 0.0001"] * 40),
        "Long equation " * 20,
        str(path),
        figure_3d=figure,
        fit_info={
            "fit_func": lambda x, a: a * x,
            "params": [1],
            "cov": np.eye(1),
            "x_names": ["x"],
        },
    )
    root.update()
    assert win.winfo_width() <= int(win.winfo_screenwidth() * 0.9)
    assert win.winfo_height() <= int(win.winfo_screenheight() * 0.85)
    if interactive:
        assert win.matplotlib_canvas is not None

    def assert_visible(button):
        assert button.winfo_ismapped()
        assert button.winfo_width() >= button.winfo_reqwidth()
        assert button.winfo_height() >= button.winfo_reqheight()
        assert button.winfo_rootx() >= win.winfo_rootx()
        assert button.winfo_rooty() >= win.winfo_rooty()
        assert (
            button.winfo_rootx() + button.winfo_width()
            <= win.winfo_rootx() + win.winfo_width()
        )
        assert (
            button.winfo_rooty() + button.winfo_height()
            <= win.winfo_rooty() + win.winfo_height()
        )

    for button in (win.accept_button, win.prediction_button):
        assert_visible(button)

    if sys.platform == "win32":
        win.state("zoomed")
        root.update()
        for button in (win.accept_button, win.prediction_button):
            assert_visible(button)
        win.state("normal")
        root.update()

    width, height = win.minsize()
    win.geometry(f"{width}x{height}")
    root.update()
    for button in (win.accept_button, win.prediction_button):
        assert_visible(button)

    canvas = next(
        child
        for frame in win.winfo_children()
        for child in frame.winfo_children()
        if isinstance(child, tk.Canvas)
    )
    assert canvas.yview()[1] < 1
    canvas.yview_moveto(1)
    root.update()
    assert canvas.yview()[1] == pytest.approx(1.0)
    assert_visible(win.accept_button)
    if interactive:
        path.unlink()
    win.accept_button.invoke()
    root.update()
    assert not win.winfo_exists()
    if interactive:
        assert path.stat().st_size > 0
