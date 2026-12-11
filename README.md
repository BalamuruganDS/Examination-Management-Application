# Examination-Management-Application
Flask and Vue based application for with API, CRUD, Database and Asynchronous jobs with Celery and Redis.
The full-stack web application designed to manage academic examinations, course bookings, and administrative workflows.
The system features role-based access control, asynchronous background reporting via Celery, data caching,PDF exports and CSV data exports.

## Features

**Admin**
- Dashboard statistics and overview
- Manage courses, examiners, and view students
- Create and manage examinations (rubrics, schedule, booking windows)
- Assign examiners to examinations; reassign examiners on slots
- View, cancel, and reschedule bookings; cancel slots
- Review evaluations and publish results
- Download the current examination report as a **PDF**

**Examiner**
- Dashboard and profile management
- View assigned examinations
- Create, edit, cancel, and delete exam slots
- View bookings for their slots
- Evaluate students against rubric criteria (pending list and history)
- Mark an examination as complete

**Student**
- Dashboard and profile management
- Book, cancel, and reschedule examination slots
- Mark attendance
- Export examination history as a **CSV** (generated in the background)

**System**
- JWT authentication with role-based authorization
- Redis caching for frequently requested data
- Daily exam reminder emails and booking confirmation emails
- Monthly examination report emailed automatically



## Tech Stack

| Layer      | Technologies                                                   |
| ---------- | -------------------------------------------------------------- |
| Backend    | Python, Flask, Flask-SQLAlchemy, Flask-JWT-Extended, Flask-CORS |
| Frontend   | Vue 3, Vite, Bootstrap 5                                       |
| Database   | SQLite or PostgreSQL (SQLAlchemy ORM)                          |
| Async jobs | Celery, Celery Beat, Redis (Memurai on Windows)                |
| Reports    | ReportLab (PDF), CSV                                           |
| Email      | SMTP                                                           |

---

## Project Structure

```
Examination-Management-Application/
├── backend/
│   ├── app.py              # Flask app factory and entry point
│   ├── celery_app.py       # Celery config and beat schedule
│   ├── extensions.py       # db and JWT extension instances
│   ├── seed.py             # Creates tables, roles, and default admin
│   ├── requirements.txt
│   ├── models/             # SQLAlchemy models
│   ├── routes/
│   │   ├── auth.py         # Login, register, logout, current user
│   │   ├── decorators.py   # role_required decorator
│   │   └── dashboards/     # admin.py, examiner.py, student.py
│   ├── services/           # cache_service.py, email_service.py
│   └── tasks/              # reminder, report, and export Celery tasks
└── frontend/
    ├── index.html
    ├── package.json
    └── src/
        ├── App.vue, main.js
        ├── components/     # Login, Register, ExaminationTable
        ├── views/          # AdminDashboard, ExaminerDashboard, StudentDashboard
        └── assets/         # Stylesheets




## Database

SQLite defaults to `backend/examination.db`. Set `DATABASE_URL` to use a PostgreSQL database.

| Table                   | Purpose                                                          |
| ----------------------- | ---------------------------------------------------------------- |
| `roles`                 | Admin, Examiner, Student                                         |
| `users`                 | Unified accounts for all roles (hashed passwords, active flag)   |
| `examiner_profiles`     | Examiner contact details, department, status                     |
| `student_profiles`      | Roll number and department                                       |
| `courses`               | Course code, name, description, status                           |
| `examinations`          | Exam type, duration, max marks, slot creation/booking windows, status |
| `examination_schedules` | Examination date                                                 |
| `examination_rubrics`   | Evaluation criteria with max marks and weightage                 |
| `examination_examiners` | Examiners assigned to an examination                             |
| `examination_slots`     | Date, time, capacity, available seats, examiner, meeting link    |
| `bookings`              | Student bookings for slots (default status: `Booked`)            |
| `booking_history`       | Audit trail of booking changes (old/new slot, action, changed by) |
| `evaluations`           | Total marks, remarks, status per booking                         |
| `evaluation_criteria`   | Marks awarded per rubric criterion                               |



### Admin (`/api/admin`)

| Method                  | Endpoint                          | Description                          |
| ----------------------- | --------------------------------- | ------------------------------------ |
| `GET`                   | `/dashboard/stats`, `/dashboard/overview` | Dashboard data               |
| `GET`                   | `/reports/current`                | Current examination report           |
| `GET`                   | `/reports/current/download`       | Download report as PDF               |
| `GET` / `POST`          | `/courses`                        | List / create courses                |
| `PUT` / `DELETE`        | `/courses/{id}`                   | Update / delete a course             |
| `GET`                   | `/students`, `/students/{id}`     | List / view students                 |
| `GET` / `POST`          | `/examiners`                      | List / create examiners              |
| `GET` / `DELETE`        | `/examiners/{id}`                 | View / delete an examiner            |
| `PUT`                   | `/examiners/{id}/status`          | Activate / deactivate an examiner    |
| `GET` / `POST`          | `/examinations`                   | List / create examinations           |
| `GET` / `PUT` / `DELETE`| `/examinations/{id}`              | View / update / delete an examination|
| `PUT`                   | `/examinations/{id}/examiners`    | Assign examiners                     |
| `GET`                   | `/slots`, `/slots/{id}`           | List / view slots                    |
| `PUT`                   | `/slots/{id}/cancel`              | Cancel a slot                        |
| `PUT`                   | `/slots/{id}/reassign-examiner`   | Reassign slot examiner               |
| `GET`                   | `/bookings`, `/bookings/{id}`     | List / view bookings                 |
| `PUT`                   | `/bookings/{id}/cancel`           | Cancel a booking                     |
| `PUT`                   | `/bookings/{id}/reschedule`       | Reschedule a booking                 |
| `GET`                   | `/results`                        | List results                         |
| `PUT`                   | `/results/{evaluation_id}/publish`| Publish a result                     |

### Examiner (`/api/examiner`)

| Method           | Endpoint                          | Description                    |
| ---------------- | --------------------------------- | ------------------------------ |
| `GET` / `PUT`    | `/profile`                        | View / update profile          |
| `GET`            | `/dashboard`                      | Dashboard data                 |
| `GET`            | `/examinations`                   | Assigned examinations          |
| `GET` / `POST`   | `/slots`                          | List / create slots            |
| `PUT` / `DELETE` | `/slots/{id}`                     | Update / delete a slot         |
| `POST`           | `/slots/{id}/cancel`              | Cancel a slot                  |
| `GET`            | `/bookings`                       | Bookings for own slots         |
| `GET`            | `/evaluations/pending`            | Evaluations awaiting marking   |
| `POST`           | `/evaluations`                    | Submit an evaluation           |
| `GET`            | `/evaluations/history`            | Past evaluations               |
| `POST`           | `/examinations/{id}/complete`     | Mark examination complete      |

### Student (`/api/student`)

| Method | Endpoint                                | Description                          |
| ------ | --------------------------------------- | ------------------------------------ |
| `GET`  | `/dashboard`                            | Dashboard data                       |
| `POST` | `/bookings`                             | Book a slot                          |
| `PUT`  | `/bookings/{id}/cancel`                 | Cancel a booking                     |
| `POST` | `/bookings/{id}/attendance`             | Mark attendance                      |
| `PUT`  | `/profile`                              | Update profile                       |
| `POST` | `/export-history`                       | Start a CSV export job               |
| `GET`  | `/export-history/{task_id}`             | Check export status                  |
| `GET`  | `/export-history/{task_id}/download`    | Download the exported CSV            |

---



## Background Jobs

| Task                                  | Trigger                   | Description                                  |
| ------------------------------------- | ------------------------- | -------------------------------------------- |
| `send_daily_exam_reminders`           | Celery Beat (daily)       | Emails students about next-day examinations  |
| `generate_monthly_exam_report`        | Celery Beat (1st of month, 08:00) | Generates and emails the monthly report |
| `send_booking_confirmation`           | On booking                | Sends a booking confirmation email           |
| `export_student_history`              | Student request           | Builds a CSV and emails a ready notification |

Celery uses Redis database `0` as broker and result backend; the cache layer uses database `1` by default. Timezone is `Asia/Kolkata`.

---

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js `^22.18.0` or `>=24.12.0`
- Redis (Linux/macOS) or Memurai (Windows)

The full app needs **five processes**: Redis/Memurai, Flask backend, Vue frontend, Celery worker, and Celery beat.

### 1. Redis / Memurai

Make sure it is running before starting Celery:

```bash
cd backend 
memurai-cli ping      # Windows; expected output: PONG
redis-cli ping        # Linux/macOS; expected output: PONG
```

### 2. Backend (Terminal 1)

```bash
cd backend
python -m venv venv
venv\Scripts\activate            # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python seed.py                   # creates tables, roles, and default admin
python app.py                    # http://127.0.0.1:5000
```

### 3. Frontend (Terminal 2)

```bash
cd frontend
npm install
npm run dev                      # http://localhost:5173
```

### 4. Celery Worker (Terminal 3)

```bash
cd backend
python -m celery -A celery_app:celery worker --loglevel=info --pool=solo
```

### 5. Celery Beat (Terminal 4)

```bash
cd backend
python -m celery -A celery_app:celery beat --loglevel=info
```

---

## Environment Variables

Create a `backend/.env` file (loaded with `python-dotenv`):

```env
SECRET_KEY=change-me
JWT_SECRET_KEY=change-me-too
REDIS_URL=redis://localhost:6379/1

# SMTP settings for reminder, report, and export emails
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your-email@example.com
MAIL_PASSWORD=your-app-password
MAIL_DEFAULT_SENDER=your-email@example.com
```

If `SECRET_KEY` / `JWT_SECRET_KEY` are not set, insecure development defaults are used. Always set your own values outside local development.

---

## PostgreSQL Setup

Create an empty PostgreSQL database and a role with permission to create tables in its schema. Add the connection URL to `backend/.env` and replace the sample credentials and database name.

```env
DATABASE_URL=postgresql+psycopg://emp_user:your-password@localhost:5432/examination
```

URL-encode any reserved characters in the username or password. Hosted database URLs starting with `postgres://` or `postgresql://` also work. Keep any SSL options supplied by the host in the URL.

Install the backend requirements, run `python seed.py` from `backend` on a fresh database to create the roles and development admin, then restart Flask and the Celery processes. Both use the same database setting.

Switching the URL leaves existing SQLite data in `backend/examination.db`. To retain existing accounts, bookings, and results on PostgreSQL, migrate the data before seeding the destination.

## Default Admin Account

`python seed.py` creates one Admin account if none exists. The email(24f2004871@ds.study.iitm.ac.in) and the default 
password (`Admin@123`) are defined in `backend/seed.py`.

---

## Security

- Passwords are stored as hashes (Werkzeug).
- JWT access tokens expire after 30 minutes.
- Every protected route uses the `role_required` decorator, which also rejects inactive accounts.
- CORS is limited to `http://localhost:5173` and `http://127.0.0.1:5173`.
