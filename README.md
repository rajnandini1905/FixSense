# FixSense — AI-Powered Complaint Intelligence System for Apartment Maintenance

FixSense is a full-stack, portfolio-grade apartment maintenance complaint intelligence platform built with **React (PWA)**, **FastAPI**, **PostgreSQL + SQLAlchemy**, **JWT + bcrypt RBAC**, and a **trained Scikit-learn NLP pipeline** (TF-IDF + Multinomial Naive Bayes vs Calibrated Linear SVM — no Logistic Regression, no paid external AI APIs).

---

## 1. Key Capabilities

- **3 Role-Based Workspaces (RBAC)**:
  - **Manager / Admin**: Command center KPIs, live analytics charts, recurring issue clusters, block/resident/staff provisioning, ML review queue, manual assignment & reassignment, dispute resolution, and 3-day SLA overdue escalation.
  - **Resident / Tenant**: Personal dashboard, AI-assisted complaint submission with live category + urgency preview, strict data isolation (own complaints only), status timeline, close resolved complaints, or reopen unresolved issues.
  - **Maintenance Staff**: Assigned task queue, priority view, accept/start work, enter resolution notes, mark resolved, and view completed work history (strictly limited to assigned tickets).
- **Real ML Category Classification Pipeline**:
  - 1,056 deduplicated labeled apartment maintenance complaints across **8 categories**: Plumbing, Electrical, Cleaning, HVAC, Security, Structural Maintenance, Appliances, and Pest Control.
  - Shared preprocessing (`ml/preprocessing.py`), TF-IDF (`ngram_range=(1,2)`, `sublinear_tf=True`), stratified 80/20 split, 5-fold cross-validation, comparing **Multinomial Naive Bayes** and **Calibrated LinearSVC (SVM)**.
  - Confidence-threshold routing (`ML_CONFIDENCE_THRESHOLD=0.45`): uncertain predictions are flagged for manager review rather than blindly auto-assigned.
- **Separate Rule-Based Urgency Engine (`app/services/urgency.py`)**:
  - Decoupled from ML category classification so safety hazards (gas leaks, live wires, sparking sockets, active flooding, security threats) reliably trigger `Critical` / `High` alerts.
- **Intelligent Staff Assignment (`app/services/assignment.py`)**:
  - Scores technicians using expertise match (55 pts), availability (25 pts), and remaining workload capacity (20 pts). Every assignment/reassignment decision is logged in `complaint_assignments`.
- **Recurring Complaint Intelligence (`app/services/recurring.py`)**:
  - Groups similar maintenance complaints inside the **same apartment block** within a **rolling 7-day window** using **TF-IDF + cosine similarity**.
- **Strict Complaint Lifecycle State Machine**:
  - `Submitted → Assigned → In Progress → Resolved → Closed` (+ Resident reopen from `Resolved`/`Closed` → `Submitted` with dispute tracking).
- **Progressive Web App (PWA) & Notifications**:
  - Installable `manifest.json`, offline-shell `sw.js` service worker with push notification event hooks, and real database-backed in-app notification drawer.

---

## 2. Architecture & Database Schema

```
React PWA (Vite) ──(JWT Bearer)──► FastAPI REST API ──► SQLAlchemy ORM ──► PostgreSQL
                                        │
                                        ├──► MLInferenceService (joblib TF-IDF + NB/SVM)
                                        ├──► Urgency Engine (safety rules)
                                        ├──► Smart Staff Assigner (expertise + load)
                                        └──► Recurring Detector (TF-IDF cosine clustering)
```

### Core SQLAlchemy Models (`backend/app/models/`)
- `users`: Auth credentials (`password_hash` via bcrypt, never returned), role enum (`manager`, `resident`, `staff`).
- `apartment_blocks`: Residential towers/wings (`name`, `code`, `floors`, `total_units`).
- `residents`: 1:1 with `users`, FK to `apartment_blocks`, unique `(block_id, unit_number)`.
- `maintenance_staff`: 1:1 with `users`, `primary_category`, JSON `expertise_categories`, `is_available`, `max_active_tasks`.
- `complaints`: Complaint text, ML fields (`predicted_category`, `final_category`, `ml_confidence`, `ml_probabilities`, `needs_manager_review`), urgency fields (`urgency`, `urgency_reasons`), workflow state, timestamps, dispute/reopen flags.
- `complaint_assignments`: Full history of auto/manual/reassignment decisions and match scores.
- `complaint_status_history`: Immutable audit trail of every status transition and actor.
- `notifications`: Role-targeted alerts for assignments, status updates, resolutions, reopens, low-confidence ML triage, and recurring clusters.

---

## 3. ML Evaluation Summary

Generated via `python -m ml.train` (stored in `backend/ml/artifacts/evaluation_report.json`):

| Model | Test Accuracy | Macro F1 | 5-Fold CV Macro F1 |
| --- | ---: | ---: | ---: |
| **Multinomial Naive Bayes** *(selected)* | **100.00%** | **100.00%** | **99.53%** |
| Support Vector Machine (Calibrated LinearSVC) | 100.00% | 100.00% | 99.53% |

> **Transparency Note**: The 1,056-sample dataset is deduplicated after text cleaning to eliminate train/test leakage, but because it is built from structured maintenance templates across distinct vocabularies, hold-out metrics are near 100%. In real-world apartment deployments with noisy or multi-issue resident writing, accuracy would be lower — which is why FixSense includes configurable confidence-threshold routing (`0.45`) to manager review.

---

## 4. Quick Start (Local Development)

### A. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # Edit DATABASE_URL & JWT_SECRET_KEY
```

Create the PostgreSQL database `fixsense` (e.g., via `psql` or pgAdmin):
```sql
CREATE DATABASE fixsense;
```

Train the ML model, initialize/seed PostgreSQL, and start FastAPI:
```powershell
python -m ml.generate_dataset
python -m ml.train
python -m app.db.init_db
uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://127.0.0.1:8000/docs`.

### B. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### C. Demo Accounts (Seeded by `init_db.py`)
| Role | Email | Password |
| --- | --- | --- |
| Manager | `manager@fixsense.io` | `Manager@123` |
| Resident (Unit A-402) | `resident@fixsense.io` | `Resident@123` |
| Staff (Plumbing · EMP-101) | `staff@fixsense.io` | `Staff@123` |

---

## 5. Running Automated Tests

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

Tests cover JWT auth, bcrypt security, RBAC enforcement, resident & staff data isolation, strict status transition validation, reopen/dispute workflow, ML inference & urgency separation, recurring complaint clustering, and manager analytics.

---

## 6. Known Limitations
- The ML dataset is synthetic/template-based; training on anonymized real apartment tickets will further improve generalization on informal/multilingual phrasing.
- Web Push notifications require VAPID keys and HTTPS in production; in-app notifications work out of the box locally without any paid external service.
