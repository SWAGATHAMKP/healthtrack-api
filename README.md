# HealthTrack API 🩺

A **production-ready REST API backend** for personal health monitoring — built with Python, Flask, and SQLite/MySQL.

Inspired by my IoT research internship at **NIT Rourkela**, where I built real-time biomedical monitoring systems using ESP32 and MAX30102 sensors. This project brings the same health-data pipeline to a web API with authentication, analytics, and automated clinical alerting.

---

## Features

- **JWT Authentication** — Secure register/login with token-based access control
- **Health Vitals Logging** — Track heart rate, SpO₂, glucose, blood pressure, and sleep hours
- **Auto Alert Engine** — Automatically flags abnormal readings against clinical thresholds (warning / critical)
- **Analytics Endpoint** — Weekly/monthly stats (avg, min, max) per metric
- **Date-Range Filtering** — Query history between any two dates
- **Role-Based Access** — Admin vs user roles; admin sees platform-wide aggregates
- **Input Validation** — Range checks on all metrics; duplicate and missing-field detection

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11 |
| Framework | Flask 3.0 |
| ORM | Flask-SQLAlchemy |
| Auth | JWT via Flask-JWT-Extended |
| Database | SQLite (dev) / MySQL (prod) |
| Deployment | Render.com |

---

## Project Structure

```
healthtrack-api/
├── app/
│   ├── __init__.py          # App factory, DB & JWT init
│   ├── models/
│   │   └── models.py        # User, Vital, Alert — 3-table relational schema
│   ├── routes/
│   │   ├── auth.py          # /auth endpoints
│   │   ├── vitals.py        # /vitals endpoints
│   │   └── admin.py         # /admin endpoints
│   └── utils/
│       └── alert_engine.py  # Clinical threshold checks → Alert generation
├── run.py                   # Entry point
├── requirements.txt
├── render.yaml              # Render deployment config
└── .env.example
```

---

## Database Schema

```
┌─────────────┐         ┌──────────────────────────────┐         ┌───────────────────┐
│    users    │         │           vitals              │         │      alerts        │
│─────────────│         │──────────────────────────────│         │───────────────────│
│ id (PK)     │────┐    │ id (PK)                      │    ┌────│ id (PK)           │
│ name        │    └───▶│ user_id (FK)                 │    │    │ user_id (FK)      │
│ email       │         │ heart_rate                   │    │    │ metric            │
│ password_   │         │ spo2                         │    │    │ value             │
│   hash      │         │ glucose                      │    │    │ severity          │
│ role        │    ┌───▶│ blood_pressure_systolic      │    │    │ message           │
│ created_at  │    │    │ blood_pressure_diastolic     │    │    │ triggered_at      │
└─────────────┘    │    │ sleep_hours                  │    │    │ is_read           │
                   │    │ notes                        │    │    └───────────────────┘
                   │    │ recorded_at                  │────┘
                   │    └──────────────────────────────┘
                   └──────────────────────────────────────────────────────────────────
```

---

## API Endpoints

### Auth

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| POST | `/auth/register` | Create new account | No |
| POST | `/auth/login` | Login, get JWT token | No |
| GET | `/auth/me` | Get current user profile | Yes |

### Vitals

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| POST | `/vitals/log` | Log health metrics | Yes |
| GET | `/vitals/history` | Get history with optional date filters | Yes |
| GET | `/vitals/latest` | Get most recent entry | Yes |
| GET | `/vitals/stats?days=7` | Aggregated stats over N days | Yes |
| GET | `/vitals/alerts` | Get triggered health alerts | Yes |

### Admin

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| GET | `/admin/users` | List all users with vitals count | Admin |
| GET | `/admin/stats` | Platform-wide health analytics | Admin |

---

## Sample Requests & Responses

### Register
```bash
POST /auth/register
Content-Type: application/json

{
  "name": "Swagatham",
  "email": "swagatham@example.com",
  "password": "securepass123"
}
```
```json
{
  "message": "Registration successful",
  "token": "eyJhbGciOiJIUzI1NiIs...",
  "user": { "id": 1, "name": "Swagatham", "email": "swagatham@example.com", "role": "admin" }
}
```

### Log Vitals
```bash
POST /vitals/log
Authorization: Bearer <token>
Content-Type: application/json

{
  "heart_rate": 125,
  "spo2": 92,
  "glucose": 190,
  "blood_pressure_systolic": 135,
  "blood_pressure_diastolic": 88,
  "sleep_hours": 5.5,
  "notes": "Felt dizzy after workout"
}
```
```json
{
  "message": "Vitals logged successfully",
  "vital": { "id": 1, "heart_rate": 125, "spo2": 92, ... },
  "alerts_triggered": [
    "WARNING: Heart Rate is above normal range at 125.0 bpm.",
    "WARNING: Spo2 is below normal range at 92.0 %.",
    "WARNING: Glucose is above normal range at 190.0 mg/dL."
  ]
}
```

### Get Stats
```bash
GET /vitals/stats?days=7
Authorization: Bearer <token>
```
```json
{
  "period_days": 7,
  "total_entries": 12,
  "stats": {
    "heart_rate":  { "avg": 78.3, "min": 62, "max": 125, "count": 10 },
    "spo2":        { "avg": 96.1, "min": 92, "max": 99,  "count": 8  },
    "sleep_hours": { "avg": 6.8,  "min": 4.5, "max": 8.5, "count": 7 }
  }
}
```

---

## Alert Thresholds (Clinical Reference Ranges)

| Metric | Warning Low | Critical Low | Warning High | Critical High |
|---|---|---|---|---|
| Heart Rate (bpm) | < 50 | < 40 | > 100 | > 120 |
| SpO₂ (%) | < 94 | < 90 | — | — |
| Glucose (mg/dL) | < 70 | < 54 | > 180 | > 250 |
| Sleep (hrs) | < 6 | < 4 | > 10 | — |
| BP Systolic (mmHg) | < 90 | < 70 | > 130 | > 180 |

---

## Local Setup

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/healthtrack-api.git
cd healthtrack-api

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set environment variables
cp .env.example .env
# Edit .env with your own secret keys

# 5. Run
python run.py
```

API will be live at `http://localhost:5000`

---

## Deployment (Render.com — Free)

1. Push this repo to GitHub
2. Go to [render.com](https://render.com) → New Web Service → Connect your repo
3. Render auto-detects `render.yaml` — click **Deploy**
4. Live URL will be: `https://healthtrack-api.onrender.com`

---

## Author

**Swagatham Kumar Panigrahi**
B.Tech CSE & IT | C.V. Raman Global University | 2026

- GitHub: [@YOUR_USERNAME](https://github.com/YOUR_USERNAME)
- LinkedIn: [linkedin.com/in/YOUR_PROFILE](https://linkedin.com/in/YOUR_PROFILE)
- Email: swagathamkp09@gmail.com
