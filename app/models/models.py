from datetime import datetime
from app import db


class User(db.Model):
    __tablename__ = "users"

    id           = db.Column(db.Integer, primary_key=True)
    name         = db.Column(db.String(100), nullable=False)
    email        = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role         = db.Column(db.String(20), default="user")   # "user" or "admin"
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    vitals = db.relationship("Vital", backref="user", lazy=True, cascade="all, delete-orphan")
    alerts = db.relationship("Alert", backref="user", lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id":         self.id,
            "name":       self.name,
            "email":      self.email,
            "role":       self.role,
            "created_at": self.created_at.isoformat()
        }


class Vital(db.Model):
    __tablename__ = "vitals"

    id             = db.Column(db.Integer, primary_key=True)
    user_id        = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    heart_rate     = db.Column(db.Float, nullable=True)   # bpm
    spo2           = db.Column(db.Float, nullable=True)   # %
    glucose        = db.Column(db.Float, nullable=True)   # mg/dL
    blood_pressure_systolic  = db.Column(db.Integer, nullable=True)  # mmHg
    blood_pressure_diastolic = db.Column(db.Integer, nullable=True)  # mmHg
    sleep_hours    = db.Column(db.Float, nullable=True)   # hours
    notes          = db.Column(db.String(300), nullable=True)
    recorded_at    = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":          self.id,
            "user_id":     self.user_id,
            "heart_rate":  self.heart_rate,
            "spo2":        self.spo2,
            "glucose":     self.glucose,
            "blood_pressure": f"{self.blood_pressure_systolic}/{self.blood_pressure_diastolic}"
                              if self.blood_pressure_systolic else None,
            "sleep_hours": self.sleep_hours,
            "notes":       self.notes,
            "recorded_at": self.recorded_at.isoformat()
        }


class Alert(db.Model):
    __tablename__ = "alerts"

    id           = db.Column(db.Integer, primary_key=True)
    user_id      = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    metric       = db.Column(db.String(50), nullable=False)
    value        = db.Column(db.Float, nullable=False)
    severity     = db.Column(db.String(20), nullable=False)   # "warning" or "critical"
    message      = db.Column(db.String(300), nullable=False)
    triggered_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_read      = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {
            "id":           self.id,
            "metric":       self.metric,
            "value":        self.value,
            "severity":     self.severity,
            "message":      self.message,
            "triggered_at": self.triggered_at.isoformat(),
            "is_read":      self.is_read
        }
