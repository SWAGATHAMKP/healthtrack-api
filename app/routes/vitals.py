from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func

from app import db
from app.models.models import Vital, Alert
from app.utils.alert_engine import check_and_create_alerts

vitals_bp = Blueprint("vitals", __name__)


# ── POST /vitals/log ───────────────────────────────────────────────────────────
@vitals_bp.route("/log", methods=["POST"])
@jwt_required()
def log_vital():
    user_id = int(get_jwt_identity())
    data    = request.get_json()

    # At least one metric must be provided
    metric_fields = ["heart_rate", "spo2", "glucose",
                     "blood_pressure_systolic", "blood_pressure_diastolic", "sleep_hours"]
    if not any(data.get(f) is not None for f in metric_fields):
        return jsonify({"error": "At least one health metric is required"}), 400

    # Range validations
    validations = {
        "heart_rate":  (20, 300),
        "spo2":        (50, 100),
        "glucose":     (10, 600),
        "sleep_hours": (0, 24),
        "blood_pressure_systolic":  (50, 250),
        "blood_pressure_diastolic": (30, 150),
    }
    for field, (lo, hi) in validations.items():
        val = data.get(field)
        if val is not None and not (lo <= float(val) <= hi):
            return jsonify({"error": f"{field} must be between {lo} and {hi}"}), 400

    vital = Vital(
        user_id                  = user_id,
        heart_rate               = data.get("heart_rate"),
        spo2                     = data.get("spo2"),
        glucose                  = data.get("glucose"),
        blood_pressure_systolic  = data.get("blood_pressure_systolic"),
        blood_pressure_diastolic = data.get("blood_pressure_diastolic"),
        sleep_hours              = data.get("sleep_hours"),
        notes                    = data.get("notes", "").strip() or None,
    )
    db.session.add(vital)
    db.session.commit()

    # Auto-generate alerts for abnormal readings
    triggered = check_and_create_alerts(vital)
    alert_msgs = [a.message for a in triggered]

    return jsonify({
        "message":         "Vitals logged successfully",
        "vital":           vital.to_dict(),
        "alerts_triggered": alert_msgs
    }), 201


# ── GET /vitals/history ────────────────────────────────────────────────────────
@vitals_bp.route("/history", methods=["GET"])
@jwt_required()
def history():
    user_id = int(get_jwt_identity())

    # Optional date filters  ?from=YYYY-MM-DD&to=YYYY-MM-DD
    from_date = request.args.get("from")
    to_date   = request.args.get("to")
    limit     = int(request.args.get("limit", 50))
    limit     = min(limit, 200)  # cap at 200

    query = Vital.query.filter_by(user_id=user_id)

    if from_date:
        try:
            query = query.filter(Vital.recorded_at >= datetime.strptime(from_date, "%Y-%m-%d"))
        except ValueError:
            return jsonify({"error": "Invalid 'from' date format. Use YYYY-MM-DD"}), 400

    if to_date:
        try:
            end = datetime.strptime(to_date, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(Vital.recorded_at < end)
        except ValueError:
            return jsonify({"error": "Invalid 'to' date format. Use YYYY-MM-DD"}), 400

    records = query.order_by(Vital.recorded_at.desc()).limit(limit).all()

    return jsonify({
        "count":   len(records),
        "records": [v.to_dict() for v in records]
    }), 200


# ── GET /vitals/latest ─────────────────────────────────────────────────────────
@vitals_bp.route("/latest", methods=["GET"])
@jwt_required()
def latest():
    user_id = int(get_jwt_identity())
    vital   = Vital.query.filter_by(user_id=user_id)\
                         .order_by(Vital.recorded_at.desc()).first()
    if not vital:
        return jsonify({"message": "No vitals logged yet"}), 404
    return jsonify({"latest": vital.to_dict()}), 200


# ── GET /vitals/stats ──────────────────────────────────────────────────────────
@vitals_bp.route("/stats", methods=["GET"])
@jwt_required()
def stats():
    user_id = int(get_jwt_identity())

    # Default: last 7 days
    days  = int(request.args.get("days", 7))
    days  = min(days, 90)
    since = datetime.utcnow() - timedelta(days=days)

    records = Vital.query.filter(
        Vital.user_id    == user_id,
        Vital.recorded_at >= since
    ).all()

    if not records:
        return jsonify({"message": f"No data in the last {days} days"}), 404

    def compute(values):
        vals = [v for v in values if v is not None]
        if not vals:
            return None
        return {
            "avg":   round(sum(vals) / len(vals), 2),
            "min":   min(vals),
            "max":   max(vals),
            "count": len(vals)
        }

    return jsonify({
        "period_days": days,
        "total_entries": len(records),
        "stats": {
            "heart_rate":  compute([r.heart_rate  for r in records]),
            "spo2":        compute([r.spo2         for r in records]),
            "glucose":     compute([r.glucose      for r in records]),
            "sleep_hours": compute([r.sleep_hours  for r in records]),
            "blood_pressure_systolic":  compute([r.blood_pressure_systolic  for r in records]),
            "blood_pressure_diastolic": compute([r.blood_pressure_diastolic for r in records]),
        }
    }), 200


# ── GET /vitals/alerts ─────────────────────────────────────────────────────────
@vitals_bp.route("/alerts", methods=["GET"])
@jwt_required()
def get_alerts():
    user_id  = int(get_jwt_identity())
    unread   = request.args.get("unread", "false").lower() == "true"

    query = Alert.query.filter_by(user_id=user_id)
    if unread:
        query = query.filter_by(is_read=False)

    alerts = query.order_by(Alert.triggered_at.desc()).limit(50).all()

    # Mark all as read
    for a in alerts:
        a.is_read = True
    db.session.commit()

    return jsonify({
        "count":  len(alerts),
        "alerts": [a.to_dict() for a in alerts]
    }), 200
