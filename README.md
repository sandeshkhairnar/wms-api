# Warehouse Management System (WMS) - Backend API

Django REST Framework backend for the IIT Bombay 5×5 Automated Warehouse Floor System.

## Supported Runtime
- **Python:** 3.12+ (tested on Python 3.12.3)
- **Framework:** Django 5.1+, Django REST Framework 3.17+

## Repository Overview & Links
- **API Repository:** [https://github.com/sandeshkhairnar/wms-api](https://github.com/sandeshkhairnar/wms-api)
- **UI Repository:** [https://github.com/sandeshkhairnar/wms-ui](https://github.com/sandeshkhairnar/wms-ui)
- **Primary Documentation:** See [DESIGN.md](https://github.com/sandeshkhairnar/wms-ui/blob/main/DESIGN.md) and [AI_USAGE.md](https://github.com/sandeshkhairnar/wms-ui/blob/main/AI_USAGE.md) in the UI repository root.

---

## Local Setup & Evaluation Execution

The backend strictly conforms to the automated evaluation conventions:
- Supports SQLite locally, dynamically respecting `SQLITE_PATH` when set by the evaluation harness.
- Supports `python manage.py migrate --noinput`.
- Supports `python manage.py runserver 127.0.0.1:<port> --noreload`.
- Supports `python manage.py seed_demo`.

### 1. Environment Setup
```bash
# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Database Migrations
```bash
python manage.py migrate --noinput
```

### 3. Seed Demo Accounts & Floor Data
```bash
python manage.py seed_demo
```
The seed command is fully idempotent: running it multiple times updates accounts and ensures consistent warehouse state without duplicating data or destroying non-demo records.

### 4. Start the Development Server
```bash
python manage.py runserver 127.0.0.1:8000 --noreload
```

---

## Evaluation Configuration (`evaluation.json`)

The repository includes `evaluation.json`:
```json
{
  "env": {
    "DJANGO_ALLOWED_HOSTS": "127.0.0.1,localhost,*",
    "CORS_ALLOWED_ORIGINS": "{ui_url}"
  },
  "setup_commands": [
    "python manage.py seed_demo"
  ],
  "ready_path": "/health/"
}
```

---

## Environment Variables

| Variable | Description | Default (Local) |
|---|---|---|
| `SQLITE_PATH` | File path for SQLite database during local evaluation | `BASE_DIR / db.sqlite3` |
| `DATABASE_URL` | PostgreSQL connection string (for hosted production, e.g. Neon) | *None (falls back to SQLite)* |
| `DJANGO_SECRET_KEY` | Django secret key | Built-in fallback for evaluation |
| `DJANGO_DEBUG` | Debug mode toggle | `True` locally, `False` in prod |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated allowed hostnames | `127.0.0.1,localhost,*` |
| `EVAL_ADMIN_USERNAME` | Admin username for evaluation | `demo_admin` |
| `EVAL_ADMIN_PASSWORD` | Admin password for evaluation | Secure disposable fallback |
| `EVAL_AUDITOR_USERNAME` | Auditor username for evaluation | `demo_auditor` |
| `EVAL_AUDITOR_PASSWORD` | Auditor password for evaluation | Secure disposable fallback |
| `EVAL_TECHNICIAN_USERNAME` | Technician username for evaluation | `demo_technician` |
| `EVAL_TECHNICIAN_PASSWORD` | Technician password for evaluation | Secure disposable fallback |

---

## Demo Accounts
- **Admin:** `demo_admin`
- **Auditor:** `demo_auditor`
- **Technician:** `demo_technician`

*(Passwords are supplied via environment variables during local evaluation and through the submission form for hosted deployment. ).*

---

## Material Differences: Local Evaluation vs. Hosted Deployment

| Aspect | Local Evaluation | Hosted Deployment (Render + Neon) |
|---|---|---|
| **Database** | SQLite (`SQLITE_PATH` or `db.sqlite3`) | Managed PostgreSQL on Neon (`DATABASE_URL`) |
| **App Server** | `python manage.py runserver 127.0.0.1:<port> --noreload` | `gunicorn wms_project.wsgi:application` |
| **Debug Mode** | `DJANGO_DEBUG=True` (default) | `DJANGO_DEBUG=False` |
| **Row Locking** | SQLite treats `select_for_update()` as a no-op | PostgreSQL enforces row locks inside `@transaction.atomic` |
| **Cold Starts** | None | Render free tier sleeps after inactivity (~30–50s wake-up) |
