"""Unit tests for the signal-processing helpers in neuro_analytics.

All data here is synthetic: no participant or patient data is used.
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from neuro_analytics import extract_neurological_features, lowpass_filter


def make_session(velocities, pressure=0.5, dt=0.01):
    points = [
        {"x": float(i), "y": 0.0, "pressure": pressure, "dt": dt, "velocity": float(v)}
        for i, v in enumerate(velocities)
    ]
    return {
        "id": 1,
        "patientId": "SYNTHETIC_SPIRAL",
        "rawKinematicData": json.dumps(points),
    }


def test_lowpass_filter_passes_short_input_through():
    data = np.array([1.0, 2.0, 3.0])
    result = lowpass_filter(data, cutoff=12.0, fs=100.0)
    assert np.array_equal(result, data)


def test_lowpass_filter_keeps_constant_signal_roughly_constant():
    data = np.full(200, 2.0)
    result = lowpass_filter(data, cutoff=12.0, fs=100.0)
    assert len(result) == len(data)
    assert np.allclose(result, 2.0, atol=0.05)


def test_lowpass_filter_attenuates_high_frequency_oscillation():
    # Alternating +/-1 at fs=100 Hz is far above the 12 Hz cutoff, so the
    # filtered signal should be driven to ~0. filtfilt has an unavoidable
    # edge transient in the first/last few samples (its padding extension
    # cannot represent a Nyquist-rate alternation), so attenuation is
    # asserted on the settled interior, plus overall mean amplitude.
    data = np.array([1.0, -1.0] * 100)
    result = lowpass_filter(data, cutoff=12.0, fs=100.0)
    assert np.max(np.abs(result[20:-20])) < 0.05
    assert np.mean(np.abs(result)) < 0.1


def test_extract_features_for_steady_movement():
    report = extract_neurological_features(make_session([1.0] * 100))
    assert report is not None
    assert report["id"] == 1
    assert report["hesitation_percentage"] == 0.0
    assert report["estimated_oscillation_hz"] == 0.0
    assert report["mean_pressure"] == 0.5
    assert report["pressure_variance"] == 0.0


def test_extract_features_for_stationary_stylus():
    report = extract_neurological_features(make_session([0.0] * 100))
    assert report is not None
    assert report["hesitation_percentage"] == 100.0


def test_extract_features_rejects_too_few_points():
    assert extract_neurological_features(make_session([1.0] * 5)) is None


def test_extract_features_rejects_malformed_json():
    session = {"id": 2, "patientId": "SYNTHETIC", "rawKinematicData": "not-json"}
    assert extract_neurological_features(session) is None


def test_extract_features_rejects_missing_payload():
    assert extract_neurological_features({"id": 3, "patientId": "SYNTHETIC"}) is None
