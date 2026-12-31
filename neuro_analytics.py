import json
import logging

import requests
import numpy as np
from scipy.signal import butter, filtfilt, find_peaks

logger = logging.getLogger(__name__)


def fetch_patient_sessions():
    """Fetch stored drawing sessions from the local Spring Boot backend."""
    url = "http://localhost:8080/api/v1/assessment/sessions"
    try:
        print("[BACKEND] Pulling drawing sessions for feature extraction...")
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"[SUCCESS] Retrieved {len(data)} session entries from the backend.")
            return data
        print(f"[API ERROR] Status code: {response.status_code}")
        return []
    except requests.RequestException as e:
        logger.warning("Failed connecting to backend server: %s", e)
        print(f"[NETWORK ERROR] Failed connecting to backend server: {e}")
        return []

def lowpass_filter(data, cutoff=15.0, fs=200.0, order=2):
    """Low-pass filter that reduces high-frequency digitizer noise in a signal."""
    if len(data) <= 6:  
        return data
    try:
        nyq = 0.5 * fs
        normal_cutoff = cutoff / nyq
        # Guardrail against invalid cutoff ratios if fs calculations drop
        if normal_cutoff >= 1.0 or normal_cutoff <= 0:
            normal_cutoff = 0.99
        b, a = butter(order, normal_cutoff, btype='low', analog=False)
        # Use scipy's default padding length (3 * filter length) so the
        # edge transient settles as quickly as possible, capped so short
        # inputs still satisfy filtfilt's len(data) > padlen requirement.
        padlen = min(len(data) - 1, 3 * max(len(a), len(b)))
        return filtfilt(b, a, data, padlen=padlen)
    except (ValueError, TypeError) as e:
        # Documented fallback: if the filter cannot be applied (for example
        # an invalid cutoff for the sampling rate), return the raw data so
        # callers still get a usable series, and log why.
        logger.warning("Low-pass filter failed (%s); returning raw data.", e)
        return data

def extract_neurological_features(session):
    """Compute descriptive movement features from one recorded session.

    These are research-prototype summary statistics, not clinical
    biomarkers and not a diagnosis.
    """
    session_id = session.get("id")
    patient_id = session.get("patientId")
    raw_json_str = session.get("rawKinematicData")
    
    if not raw_json_str:
        return None
        
    try:
        data_points = json.loads(raw_json_str)
    except (json.JSONDecodeError, TypeError) as e:
        logger.warning("Skipping session %s: malformed kinematic JSON (%s).",
                       session_id, e)
        return None

    if len(data_points) < 15:
        return None
        
    pressures = np.array([pt.get("pressure", 0) for pt in data_points])
    velocities = np.array([pt.get("velocity", 0) for pt in data_points])
    dts = np.array([pt.get("dt", 0.005) for pt in data_points])
    
    avg_dt = np.mean(dts) if np.mean(dts) > 0 else 0.005
    fs = 1.0 / avg_dt
    
    cleaned_velocities = lowpass_filter(velocities, cutoff=12.0, fs=fs, order=2)
    
    # 1. Micro-Hesitations
    hesitation_threshold = 0.02 
    hesitations = np.sum(cleaned_velocities < hesitation_threshold)
    hesitation_ratio = (hesitations / len(cleaned_velocities)) * 100
    
    # 2. Oscillation-frequency estimate from velocity-change peaks
    velocity_diffs = np.abs(np.diff(cleaned_velocities))
    peaks, _ = find_peaks(velocity_diffs, prominence=0.001, distance=max(1, int(fs/20)))
    tremor_frequency = len(peaks) / max(0.1, np.sum(dts))
    
    if np.max(velocity_diffs) < 0.005:
        tremor_frequency = 0.0

    mean_pressure = np.mean(pressures)
    pressure_variance = np.var(pressures)

    return {
        "id": session_id,
        "patient": patient_id,
        "hesitation_percentage": round(hesitation_ratio, 2),
        "estimated_oscillation_hz": round(tremor_frequency, 2),
        "mean_pressure": round(mean_pressure, 4),
        "pressure_variance": round(pressure_variance, 6)
    }

def run_diagnostic_suite():
    sessions = fetch_patient_sessions()
    if not sessions:
        print("[ANALYTICS] No drawing sessions found in the backend.")
        return
        
    print("\n" + "="*60)
    print("      NEUROSKETCH AI - DESCRIPTIVE MOVEMENT FEATURES (RESEARCH PROTOTYPE)")
    print("="*60)
    
    for session in sessions:
        report = extract_neurological_features(session)
        if report:
            print(f"\n[Session ID: {report['id']}] - Profile: {report['patient']}")
            print(f" └── Low-velocity share       : {report['hesitation_percentage']}% of samples")
            print(f" └── Oscillation estimate     : {report['estimated_oscillation_hz']} Hz")
            print(f" └── Mean Stylus Pressure      : {report['mean_pressure']} units (Variance: {report['pressure_variance']})")
            
            # Descriptive only: these numbers describe this recording.
            # They are not a screening result and must not be read as a
            # diagnosis or a health judgement about the participant.
            print(" ℹ️  Descriptive research metrics only - not a medical assessment.")
    print("\n" + "="*60)

if __name__ == "__main__":
    run_diagnostic_suite()