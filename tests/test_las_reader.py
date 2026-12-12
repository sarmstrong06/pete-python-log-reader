"""Tests for LAS reading, using the same calls as main.py (lasio.read + las.df())."""
import numpy as np
import pytest
import lasio

LAS_HEADER = """~Version
VERS. 2.0 : CWLS LOG ASCII STANDARD - VERSION 2.0
WRAP. NO  : ONE LINE PER DEPTH STEP
~Well
STRT.FT 5000.0 : START DEPTH
STOP.FT 5002.0 : STOP DEPTH
STEP.FT 1.0    : STEP
NULL.   -999.25 : NULL VALUE
WELL.   TEST-1 : WELL NAME
"""


def write_las(tmp_path, body):
    path = tmp_path / "test.las"
    path.write_text(body)
    return path


def test_normal_read(tmp_path):
    path = write_las(tmp_path, LAS_HEADER + """~Curve
DEPT.FT : Depth
GR.GAPI : Gamma ray
RHOB.G/CC : Bulk density
~ASCII
5000.0 50.0 2.30
5001.0 60.0 2.35
5002.0 70.0 2.40
""")
    las = lasio.read(path)
    assert [c.mnemonic for c in las.curves] == ["DEPT", "GR", "RHOB"]
    assert las.well.WELL.value == "TEST-1"
    assert {c.mnemonic: c.unit for c in las.curves}["GR"] == "GAPI"

    data = las.df().reset_index()
    assert list(data.columns) == ["DEPT", "GR", "RHOB"]
    np.testing.assert_allclose(data["DEPT"], [5000.0, 5001.0, 5002.0])
    np.testing.assert_allclose(data["GR"], [50.0, 60.0, 70.0])
    np.testing.assert_allclose(data["RHOB"], [2.30, 2.35, 2.40])


def test_null_values_become_missing(tmp_path):
    path = write_las(tmp_path, LAS_HEADER + """~Curve
DEPT.FT : Depth
GR.GAPI : Gamma ray
~ASCII
5000.0 50.0
5001.0 -999.25
5002.0 70.0
""")
    las = lasio.read(path)
    data = las.df().reset_index()
    assert data["GR"].isna().tolist() == [False, True, False]
    assert data["GR"].iloc[0] == 50.0
    assert data["GR"].iloc[2] == 70.0
    assert not data["DEPT"].isna().any()
    assert np.isnan(las["GR"][1])


def test_curveless_file_current_behaviour(tmp_path):
    # Header only: no ~Curve / ~ASCII sections.
    path = write_las(tmp_path, LAS_HEADER)
    las = lasio.read(path)
    assert las.well.WELL.value == "TEST-1"
    assert len(las.curves) == 0
    # Current behaviour: building a DataFrame from zero curves raises.
    with pytest.raises(ValueError):
        las.df()


def test_empty_file_current_behaviour(tmp_path):
    path = write_las(tmp_path, "")
    # Current behaviour: lasio refuses a file with no ~ sections.
    with pytest.raises(KeyError, match="No ~ sections"):
        lasio.read(path)
