from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func

from app import db
from app.models.models import User, Vital, Alert

admin_bp = Blueprint("admin", __name__)


def require_admin():
    """Returns (user, error_response) — call and check error_response is None."""
    user_id = int(get_jwt_identity())
    user    = User.query.get(user_id)
    if not user or user.role != "admin":
        return None, (jsonify({"error": "Admin access required"}), 403)
    return user, None


# ── GET /admin/users ───────────────────────────────────────────────────────────
@admin_bp.route("/users", methods=["GET"])
@jwt_required()
def list_users():
    _, err = require_admin()
    if err:
        return err

    users = User.query.order_by(User.created_at.desc()).all()
    result = []
    for u in users:
        user_dict              = u.to_dict()
        user_dict["vitals_count"] = Vital.query.filter_by(user_id=u.id).count()
        user_dict["alerts_count"] = Alert.query.filter_by(user_id=u.id).count()
        result.append(user_dict)

    return jsonify({"total_users": len(users), "users": result}), 200


# ── GET /admin/stats ───────────────────────────────────────────────────────────
@admin_bp.route("/stats", methods=["GET"])
@jwt_required()
def platform_stats():
    _, err = require_admin()
    if err:
        return err

    since_7d  = datetime.utcnow() - timedelta(days=7)
    since_30d = datetime.utcnow() - timedelta(days=30)

    total_users  = User.query.count()
    total_vitals = Vital.query.count()
    total_alerts = Alert.query.count()

    critical_alerts = Alert.query.filter_by(severity="critical").count()
    warning_alerts  = Alert.query.filter_by(severity="warning").count()

    vitals_7d  = Vital.query.filter(Vital.recorded_at >= since_7d).count()
    vitals_30d = Vital.query.filter(Vital.recorded_at >= since_30d).count()

    # Most common alert metric
    top_alert = db.session.query(
        Alert.metric,
        func.count(Alert.id).label("cnt")
    ).group_by(Alert.metric).order_by(func.count(Alert.id).desc()).first()

    return jsonify({
        "platform_overview": {
            "total_users":       total_users,
            "total_vitals_logged": total_vitals,
            "total_alerts_triggered": total_alerts,
        },
        "activity": {
            "vitals_last_7_days":  vitals_7d,
            "vitals_last_30_days": vitals_30d,
        },
        "alerts_breakdown": {
            "critical": critical_alerts,
            "warning":  warning_alerts,
            "most_flagged_metric": top_alert[0] if top_alert else None
        }
    }), 200
