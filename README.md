# Examination Management Portal V2 (MAD-II)

Role-based web app where an Admin manages courses, examinations and examiners,
Examiners create slots and evaluate students, and Students book slots and view results.

**Student:** <your name> | **Roll no:** <your roll number>

## Tech stack
Flask, Flask-SQLAlchemy, Flask-JWT-Extended, Flask-CORS, Vue 3 (Vite), vue-router,
Bootstrap 5, SQLite, Redis (Memurai on Windows), Celery.

## Prerequisites
Python 3.10+, Node 18+, Redis (Windows: Memurai Developer, running on port 6379).

## Setup and run (4 terminals)
1. **Redis:** make sure it is running (`memurai-cli ping` prints PONG).
2. **Backend:**
   ```
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```
   The database (`emp.db`) and the Admin user are created automatically on first run.
3. **Celery worker** (new terminal, venv active, in `backend`):
   ```
   celery -A celery_app.celery worker --pool=solo -l info
   ```
   Optional, for scheduled jobs: `celery -A celery_app.celery beat -l info`
4. **Frontend:**
   ```
   cd frontend
   npm install
   npm run dev
   ```
   Open http://localhost:5173

## Default Admin login
Email: `admin@emp.com` | Password: `Admin@123` (created by `backend/seed.py`)

Examiners are created by the Admin. Students register themselves.

## Email
Set `EMP_MAIL_USER` and `EMP_MAIL_PASS` Create backend/.env with EMP_MAIL_USER and EMP_MAIL_PASS (a Gmail app password). Without it, emails are printed in the worker terminal.

## Features
- JWT authentication, role-based access (Admin / Examiner / Student)
- Admin: stats, courses, examinations, rubrics, examiners, slots, bookings,
  reschedule, change examiner, publish results, search
- Examiner: dashboard, slots (only inside the slot-creation window), evaluation with rubrics
- Student: search/filter exams, book/cancel slots, history, results, profile
- Rules: one booking per exam, no overbooking, slot auto-marked Full,
  booking and slot-creation windows enforced
- Celery jobs: examiner credentials mail, daily reminders, monthly report, CSV export
- Redis caching of the examination list and exam rubrics, with expiry and invalidation

## Milestones
0 Setup, 1 DB models, 2 Auth/RBAC, 3 Admin, 4 Examiner, 5 Student,
6 Booking history and evaluation, 7 Celery jobs, 8 Redis caching.

## Issues faced and fixes
- Files created in the wrong folder (`seed.py`, `README.md`): moved to the correct folder.
- `Failed to fetch` on login: Flask was not running / CORS needed (`flask-cors`).
- Token expired during testing: increased `JWT_ACCESS_TOKEN_EXPIRES`.
- Celery `No module named 'models'`: added `backend` to `sys.path` in `celery_app.py`.
- WSL could not be installed on Windows: used Memurai (Redis-compatible) instead.