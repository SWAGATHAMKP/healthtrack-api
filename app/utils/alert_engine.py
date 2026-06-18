"""
alert_engine.py
Checks a logged Vital entry against clinical thresholds
and creates Alert records for any abnormal readings.
"""

from app import db
from app.models.models import Alert

# Clinical reference ranges
THRESHOLDS = {
    "heart_rate": {
        "warning_low":  50,
        "critical_low": 40,
        "warning_high":  100,
        "critical_high": 120,
        "unit": "bpm"
    },
    "spo2": {
        "warning_low":  94,
        "critical_low": 90,
        "unit": "%"
    },
    "glucose": {
        "warning_low":  70,
        "critical_low": 54,
        "warning_high":  180,
        "critical_high": 250,
        "unit": "mg/dL"
    },
    "sleep_hours": {
        "warning_low":  6,
        "critical_low": 4,
        "warning_high":  10,
        "unit": "hrs"
    },
    "blood_pressure_systolic": {
        "warning_high":  130,
        "critical_high": 180,
        "warning_low":   90,
        "critical_low":  70,
        "unit": "mmHg"
    }
}


def check_and_create_alerts(vital):
    """Evaluate a Vital object and insert Alert rows as needed."""
    alerts_created = []

    checks = {
        "heart_rate":            vital.heart_rate,
        "spo2":                  vital.spo2,
        "glucose":               vital.glucose,
        "sleep_hours":           vital.sleep_hours,
        "blood_pressure_systolic": vital.blood_pressure_systolic,
    }

    for metric, value in checks.items():
        if value is None:
            continue

        thresh = THRESHOLDS.get(metric)
        if not thresh:
            continue

        unit     = thresh["unit"]
        severity = None
        message  = None

        # Check critical first, then warning
        if "critical_low" in thresh and value <= thresh["critical_low"]:
            severity = "critical"
            message  = f"CRITICAL: {metric.replace('_', ' ').title()} is dangerously low at {value} {unit}."
        elif "critical_high" in thresh and value >= thresh["critical_high"]:
            severity = "critical"
            message  = f"CRITICAL: {metric.replace('_', ' ').title()} is dangerously high at {value} {unit}."
        elif "warning_low" in thresh and value < thresh["warning_low"]:
            severity = "warning"
            message  = f"WARNING: {metric.replace('_', ' ').title()} is below normal range at {value} {unit}."
        elif "warning_high" in thresh and value > thresh["warning_high"]:
            severity = "warning"
            message  = f"WARNING: {metric.replace('_', ' ').title()} is above normal range at {value} {unit}."

        if severity:
            alert = Alert(
                user_id  = vital.user_id,
                metric   = metric,
                value    = value,
                severity = severity,
                message  = message
            )
            db.session.add(alert)
            alerts_created.append(alert)

    db.session.commit()
    return alerts_created
