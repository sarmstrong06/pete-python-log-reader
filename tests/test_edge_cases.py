"""Edge cases: missing/empty data and values exactly on the cutoffs.

All inputs are made up. These tests pin down current behaviour.
"""

import warnings

import numpy as np
import pandas as pd
import pytest

from welllog.petrophysics import pay_flag
from welllog.volumetrics import net_pay_summary, ogip, ooip

CUTOFFS = dict(vsh_max=0.4, phi_min=0.08, sw_max=0.5)
NAN = np.nan


# --- pay_flag: cutoffs ---------------------------------------------------

def test_pay_flag_values_exactly_on_cutoffs_are_pay():
    assert pay_flag(0.4, 0.08, 0.5, **CUTOFFS)


@pytest.mark.parametrize("vsh, phi, sw", [
    (0.4001, 0.2, 0.3),   # just too shaly
    (0.2, 0.0799, 0.3),   # just too tight
    (0.2, 0.2, 0.5001),   # just too wet
])
def test_pay_flag_just_past_a_cutoff_is_not_pay(vsh, phi, sw):
    assert not pay_flag(vsh, phi, sw, **CUTOFFS)


# --- pay_flag: missing data ----------------------------------------------

@pytest.mark.parametrize("vsh, phi, sw", [
    (NAN, 0.2, 0.3),
    (0.2, NAN, 0.3),
    (0.2, 0.2, NAN),
])
def test_pay_flag_nan_in_any_input_is_never_pay(vsh, phi, sw):
    assert not pay_flag(vsh, phi, sw, **CUTOFFS)


def test_pay_flag_mixed_array_flags_only_complete_good_depths():
    vsh = np.array([0.2, NAN, 0.2, 0.2, 0.4])
    phi = np.array([0.2, 0.2, NAN, 0.2, 0.08])
    sw = np.array([0.3, 0.3, 0.3, NAN, 0.5])
    flag = pay_flag(vsh, phi, sw, **CUTOFFS)
    assert flag.tolist() == [True, False, False, False, True]


def test_pay_flag_all_missing_is_all_false():
    nans = np.full(4, NAN)
    flag = pay_flag(nans, nans, nans, **CUTOFFS)
    assert flag.dtype == bool
    assert not flag.any()


def test_pay_flag_empty_input_gives_empty_result():
    empty = np.array([])
    flag = pay_flag(empty, empty, empty, **CUTOFFS)
    assert flag.shape == (0,)


def test_missing_data_report_selection_matches_non_pay_nan_rows():
    # Same selection main.py uses for its "missing data" warning.
    data = pd.DataFrame({
        "DEPT": [100.0, 100.5, 101.0, 101.5],
        "VSH": [0.2, NAN, 0.2, 0.2],
        "PHI": [0.2, 0.2, NAN, 0.2],
        "SW": [0.3, 0.3, 0.3, 0.3],
    })
    data["PAY"] = pay_flag(data["VSH"], data["PHI"], data["SW"], **CUTOFFS)
    missing = data[data[["VSH", "PHI", "SW"]].isna().any(axis=1)]
    assert missing["DEPT"].tolist() == [100.5, 101.0]
    assert not data.loc[missing.index, "PAY"].any()
    assert data["PAY"].tolist() == [True, False, False, True]


# --- net_pay_summary -----------------------------------------------------

def test_net_pay_summary_nan_depths_are_excluded_from_pay_and_averages():
    depth = np.array([0.0, 1.0, 2.0, 3.0])
    vsh = np.array([0.2, NAN, 0.2, 0.2])
    phi = np.array([0.10, 0.30, NAN, 0.20])
    sw = np.array([0.4, 0.3, 0.3, 0.25])
    pay = pay_flag(vsh, phi, sw, **CUTOFFS)
    s = net_pay_summary(depth, pay, phi, sw)
    assert s["gross_ft"] == pytest.approx(4.0)
    assert s["net_pay_ft"] == pytest.approx(2.0)
    assert s["net_to_gross"] == pytest.approx(0.5)
    assert s["avg_phi"] == pytest.approx(0.15)
    assert s["avg_sw"] == pytest.approx((0.1 * 0.4 + 0.2 * 0.25) / 0.3)


def test_net_pay_summary_all_missing_has_no_pay_and_nan_averages():
    nans = np.full(3, NAN)
    depth = np.array([10.0, 11.0, 12.0])
    pay = pay_flag(nans, nans, nans, **CUTOFFS)
    s = net_pay_summary(depth, pay, nans, nans)
    assert s["gross_ft"] == pytest.approx(3.0)
    assert s["net_pay_ft"] == 0
    assert s["net_to_gross"] == 0
    assert np.isnan(s["avg_phi"]) and np.isnan(s["avg_sw"])


def test_net_pay_summary_values_on_cutoffs_count_as_pay():
    depth = np.array([0.0, 1.0])
    pay = pay_flag(np.array([0.4, 0.4]), np.array([0.08, 0.08]),
                   np.array([0.5, 0.5]), **CUTOFFS)
    s = net_pay_summary(depth, pay, np.array([0.08, 0.08]), np.array([0.5, 0.5]))
    assert s["net_pay_ft"] == pytest.approx(2.0)
    assert s["net_to_gross"] == pytest.approx(1.0)
    assert s["avg_phi"] == pytest.approx(0.08)
    assert s["avg_sw"] == pytest.approx(0.5)


def test_net_pay_summary_empty_input_gives_nan_not_an_error():
    empty = np.array([])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # numpy warns about the median of nothing
        s = net_pay_summary(empty, empty, empty, empty)
    assert np.isnan(s["gross_ft"])
    # The step of an empty depth column is NaN, so net pay is NaN too (not 0).
    assert np.isnan(s["net_pay_ft"])
    assert np.isnan(s["net_to_gross"])
    assert np.isnan(s["avg_phi"]) and np.isnan(s["avg_sw"])


# --- ooip / ogip ---------------------------------------------------------

def test_ooip_ogip_nan_inputs_propagate():
    assert np.isnan(ooip(40, 10, NAN, 0.3, 1.2))
    assert np.isnan(ooip(40, 10, 0.2, NAN, 1.2))
    assert np.isnan(ogip(40, 10, NAN, 0.3, 0.005))
    assert np.isnan(ogip(40, 10, 0.2, NAN, 0.005))


def test_ooip_ogip_from_no_pay_summary_are_nan():
    s = net_pay_summary(np.array([0.0, 1.0]), np.zeros(2, bool),
                        np.full(2, 0.1), np.full(2, 0.3))
    assert np.isnan(ooip(40, s["net_pay_ft"], s["avg_phi"], s["avg_sw"], 1.2))
    assert np.isnan(ogip(40, s["net_pay_ft"], s["avg_phi"], s["avg_sw"], 0.005))


def test_ooip_ogip_zero_net_pay_or_area_is_zero():
    assert ooip(40, 0, 0.2, 0.3, 1.2) == 0
    assert ooip(0, 10, 0.2, 0.3, 1.2) == 0
    assert ogip(40, 0, 0.2, 0.3, 0.005) == 0
    assert ogip(0, 10, 0.2, 0.3, 0.005) == 0


def test_ooip_ogip_fully_water_saturated_is_zero():
    assert ooip(40, 10, 0.2, 1.0, 1.2) == 0
    assert ogip(40, 10, 0.2, 1.0, 0.005) == 0


def test_ooip_ogip_empty_arrays_give_empty_result():
    empty = np.array([])
    assert ooip(40, empty, empty, empty, 1.2).shape == (0,)
    assert ogip(40, empty, empty, empty, 0.005).shape == (0,)
