import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from welllog.plotting import plot_logs


@pytest.fixture
def logs():
    return pd.DataFrame({
        "DEPT": [1000.0, 1001.0, 1002.0, 1003.0],
        "GR": [30.0, 60.0, 90.0, 45.0],
        "RT": [5.0, 20.0, 2.0, 50.0],
    })


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def test_plot_logs_returns_figure_with_one_track_per_curve(logs):
    fig = plot_logs(logs, ["GR", "RT"])
    assert len(fig.axes) == 2


def test_plot_logs_depth_axis_increases_downward(logs):
    fig = plot_logs(logs, ["GR"])
    assert fig.axes[0].get_ylim() == (1003.0, 1000.0)


def test_plot_logs_resistivity_is_log_scale_and_labels(logs):
    fig = plot_logs(logs, ["GR", "RT"], units={"GR": "GAPI", "RT": "OHMM", "DEPT": "M"},
                    title="Test well")
    gr_ax, rt_ax = fig.axes
    assert gr_ax.get_xscale() == "linear"
    assert rt_ax.get_xscale() == "log"
    assert gr_ax.get_xlabel() == "GR (GAPI)"
    assert gr_ax.get_ylabel() == "Depth (M)"
    assert fig._suptitle.get_text() == "Test well"


def test_plot_logs_missing_curve_raises(logs):
    with pytest.raises(KeyError):
        plot_logs(logs, ["NOPE"])


def test_plot_logs_saves_to_file(logs, tmp_path):
    out = tmp_path / "logs.png"
    plot_logs(logs, ["GR", "RT"]).savefig(out)
    assert out.stat().st_size > 0
