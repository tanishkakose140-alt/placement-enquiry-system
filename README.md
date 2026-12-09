# Placement Enquiry System

## 1. Project Introduction

The **Placement Enquiry System** is a full-stack web application built with **Django 4.2**, **Bootstrap 5.3**, and **SQLite / PostgreSQL** for a college Training & Placement (T&P) Cell. It centralizes campus placement drive notices, automated student eligibility checking, placement announcements, and structured student-to-coordinator enquiry resolution in one portal.

---

## 2. Project Objectives

- Replace scattered placement messages across emails, chat groups, and noticeboards with a single verified portal.
- Enable students to browse placement drives, filter opportunities, and check eligibility automatically against their academic profile.
- Provide a trackable enquiry system where every student question receives a unique reference ID (`ENQ-YYYY-NNNN`) and moves transparently through **Submitted -> Under Review -> Resolved**.
- Give T&P Coordinators a dedicated dashboard to publish drives, answer enquiries, manage student records, broadcast announcements, and review summary analytics.

---

## 3. Main Features

- **Role-Based Authentication & Access Control**:
  - Separate Student Login and T&P Coordinator Login portals.
  - Login using either college email or username/enrollment number (`accounts.backends.EmailOrUsernameBackend`).
  - Password reset workflow and POST-only logout.
  - Strict permission enforcement (`@student_required`, `@coordinator_required`) so students cannot access coordinator pages or other students' enquiries.
- **Placement Drives & Eligibility Engine**:
  - Browse, search, filter (branch, minimum CGPA, minimum package, status), and sort placement drives.
  - Live eligibility evaluation (`Eligible`, `Not Eligible` with reasons, or `Eligibility Information Incomplete`).
  - Coordinator drive creation, editing, archiving/restoring, and deletion with company logo validation.
- **Structured Student Enquiries**:
  - Categorized enquiry submission linked optionally to a placement drive, with validated file attachments (`.pdf`, `.png`, `.jpg`, `.jpeg`, `.doc`, `.docx`, up to 5 MB).
  - Automatic unique ID generation (`ENQ-YYYY-NNNN`) and complete `EnquiryStatusHistory` audit log.
  - Coordinator response thread and quick status updates.
- **Announcements & In-App Notifications**:
  - Public announcement board with keyword and category filtering.
  - Automatic student notifications for enquiry responses, status changes, and important announcements, with unread badge counts and mark-as-read controls.
- **Dashboards & Reports**:
  - Personalized Student Dashboard with live drive eligibility, recent enquiries, and announcements.
  - Coordinator Dashboard with real-time enquiry queues, student directory search/edit, and database-aggregated reports.

---

## 4. Technology Stack

- **Backend**: Python, Django 4.2 (`Django>=4.2,<4.3`)
- **Frontend**: Django Templates (HTML5), Bootstrap 5.3.3, Bootstrap Icons, CSS3, Vanilla JavaScript
- **Database**: SQLite (default for local development) or PostgreSQL 15 (configurable via `.env`)
- **Libraries**: `psycopg2-binary`, `python-dotenv`, `Pillow`

---

## 5. Django App Structure

```text
placement_enquiry_system/
├── config/                 # Project settings (base + settings_prod.py), root URLs, WSGI/ASGI
├── accounts/               # Student registration, login/logout, profiles, RBAC, password reset
├── placements/             # PlacementDrive model, search/filters, eligibility checks, drive CRUD
├── enquiries/              # Enquiry, EnquiryResponse, EnquiryStatusHistory & tracking views
├── announcements/          # Official T&P announcements and coordinator management
├── notifications/          # Notification model, service helpers, context processor, read views
├── dashboard/              # Home page, student/coordinator dashboards, student directory, reports
│   └── management/commands/seed_demo_data.py
├── templates/              # Shared base template, sidebars, error pages, app templates
├── static/                 # Custom CSS and JavaScript assets
├── media/                  # Uploaded company logos and enquiry attachments (gitignored)
├── .env.example            # Safe template for environment variables
├── .gitignore              # Excludes .venv, .env, local DBs, media, staticfiles, caches
├── manage.py
├── PROJECT_DEMO_GUIDE.md   # Step-by-step live college demonstration guide
└── requirements.txt
```

---

## 6. System Requirements

- **Operating System**: Windows 10/11, macOS, or Linux
- **Python**: Python 3.11 or 3.12 recommended for Django 4.2 (note: if running on Python 3.14 via an existing environment, `config/__init__.py` includes a targeted compatibility shim for Django 4.2's `BaseContext.__copy__`)
- **Database**: SQLite 3 (bundled with Python) or PostgreSQL 15+

---

## 7. Python Installation and Virtual Environment Setup

1. Verify Python is installed:
   ```bash
   python --version
   ```
2. Open a terminal in the project root folder (`placement_enquiry_system`).
3. Create a virtual environment (skip if `.venv` already exists and works):
   ```bash
   python -m venv .venv
   ```
4. Activate the virtual environment:
   - **Windows PowerShell**:
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
   - **Windows Command Prompt**:
     ```cmd
     .venv\Scripts\activate.bat
     ```
   - **macOS / Linux**:
     ```bash
     source .venv/bin/activate
     ```

> **Note on Existing `.venv`**: In this workspace, `.venv` points to `C:\Users\tanis\anaconda3\python.exe` (Python 3.14.6). If `.venv` breaks after moving/uninstalling Anaconda, delete `.venv` and recreate it with `python -m venv .venv`.

---

## 8. Dependency Installation

With the virtual environment activated, install the project packages:

```bash
pip install -r requirements.txt
```

The `requirements.txt` file installs:
- `Django>=4.2,<4.3`
- `psycopg2-binary>=2.9.9`
- `python-dotenv>=1.0.0`
- `Pillow>=10.0.0`

---

## 9. Environment Variable Configuration

Copy `.env.example` to `.env` in the project root:

```powershell
Copy-Item .env.example .env
```

Edit `.env` as needed:

```dotenv
SECRET_KEY=replace-with-a-strong-random-secret-key
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost

# Option 1 (Neon / Cloud PostgreSQL): Use DATABASE_URL
# DATABASE_URL=postgresql://USER:PASSWORD@HOST/DB_NAME?sslmode=require&channel_binding=require

# Option 2: Supported values: sqlite, postgresql
DB_ENGINE=sqlite

# PostgreSQL settings (used when DATABASE_URL is unset and DB_ENGINE=postgresql)
DB_NAME=placement_enquiry_db
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432
DB_SSLMODE=

# Email backend for password reset links
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=tnp-cell@college.edu
```

> Never commit `.env` or real database passwords to version control.

---

## 10. SQLite Setup (Default Local Setup)

SQLite works out of the box with zero external database installation:

1. Ensure `.env` has `DB_ENGINE=sqlite`.
2. Run migrations (Section 12). Django will use `db.sqlite3` in the project root.

---

## 11. PostgreSQL Setup (Local or Neon Cloud)

### Option A: Neon / Cloud PostgreSQL via `DATABASE_URL`
1. Create a PostgreSQL database (for example, on Neon) and copy its connection URI.
2. Add `DATABASE_URL` to your local `.env` file (never commit real credentials):
   ```dotenv
   DATABASE_URL=postgresql://USER:PASSWORD@HOST/DB_NAME?sslmode=require&channel_binding=require
   DB_CONN_MAX_AGE=60
   ```
3. Apply migrations and optionally seed demo data (Sections 12–14).

### Option B: Local PostgreSQL 15
1. Install and start PostgreSQL 15 on port `5432`.
2. Create the database in `psql` or pgAdmin:
   ```sql
   CREATE DATABASE placement_enquiry_db;
   ```
3. Update `.env` (leave `DATABASE_URL` unset):
   ```dotenv
   DB_ENGINE=postgresql
   DB_NAME=placement_enquiry_db
   DB_USER=postgres
   DB_PASSWORD=your_actual_postgres_password
   DB_HOST=localhost
   DB_PORT=5432
   ```
4. Apply migrations and optionally seed demo data.

---

## 12. Database Migration Commands

Check project configuration and apply all migrations:

```bash
python manage.py check
python manage.py showmigrations
python manage.py makemigrations --check --dry-run
python manage.py migrate
```

---

## 13. Creating a Superuser

To access Django Admin (`/admin/`) and manage users/groups directly:

```bash
python manage.py createsuperuser
```

Any user with `is_superuser=True`, `is_staff=True`, or membership in the `Coordinator` group can access the Coordinator portal.

---

## 14. Loading Demo Data

Load sample students, a coordinator account, placement drives, enquiries, responses, announcements, and notifications:

```bash
python manage.py seed_demo_data
```

The command is **idempotent**—running it multiple times will not create duplicate records.

---

## 15. Running the Django Development Server

Start the server locally:

```bash
python manage.py runserver
```

Then open:
- **Home Page**: http://127.0.0.1:8000/
- **Student Login**: http://127.0.0.1:8000/accounts/login/
- **Coordinator Login**: http://127.0.0.1:8000/accounts/coordinator/login/
- **Django Admin**: http://127.0.0.1:8000/admin/

---

## 16. Demo Login Credentials

After running `python manage.py seed_demo_data`, you can sign in with:

### Coordinator Account
- **Username**: `coordinator_demo`
- **Email**: `coordinator@college.edu`
- **Password**: `Coord@12345`

### Student Accounts
| Name | Enrollment Number | Email | Branch | CGPA | Backlogs | Password |
|---|---|---|---|---|---|---|
| Aarav Sharma | `0101CS231001` | `aarav.demo@college.edu` | CSE | 8.65 | 0 | `Student@12345` |
| Priya Nair | `0101IT231014` | `priya.demo@college.edu` | IT | 7.40 | 0 | `Student@12345` |
| Rohan Mehta | `0101EC231022` | `rohan.demo@college.edu` | ECE | 6.20 | 1 | `Student@12345` |
| Neha Kulkarni | `0101ME231008` | `neha.demo@college.edu` | ME | 7.90 | 0 | `Student@12345` |

---

## 17. Main Student Workflow

1. Open the home page (`/`) and explore live statistics, drives, and announcements.
2. Register a new student account (`/accounts/register/`) or log in at `/accounts/login/`.
3. View personalized metrics and eligibility summaries on the Student Dashboard (`/dashboard/student/`).
4. Browse, search, and filter placement drives (`/placements/`) and open a drive detail page to see live eligibility results (`Eligible`, `Not Eligible`, or `Incomplete`).
5. Submit a categorized enquiry (`/enquiries/submit/`) with an optional attachment and receive an `ENQ-YYYY-NNNN` tracking ID.
6. Monitor enquiry progress (`Submitted -> Under Review -> Resolved`) and coordinator replies in **My Enquiries** (`/enquiries/my/`).
7. View unread alerts in **Notifications** (`/notifications/`) and official notices in **Announcements** (`/announcements/`).
8. Update academic/contact details in **My Profile** (`/accounts/profile/`).

---

## 18. Main Coordinator Workflow

1. Sign in at `/accounts/coordinator/login/`.
2. Review overall placement, student, and enquiry metrics on the Coordinator Dashboard (`/dashboard/coordinator/`).
3. Manage student enquiries (`/enquiries/manage/`): open an enquiry, mark it **Under Review**, post an official reply, and mark it **Resolved** (automatically notifying the student).
4. Create, edit, archive/restore, or delete placement drives (`/placements/manage/`).
5. Publish, edit, or remove announcements (`/announcements/manage/`) and trigger student notifications for important notices.
6. Search, filter, inspect, and update student profiles in **Students** (`/dashboard/coordinator/students/`).
7. View category, status, branch, and resolution-rate analytics in **Reports** (`/dashboard/coordinator/reports/`).

---

## 19. Running Automated Tests

Run the full test suite across all six apps:

```bash
python manage.py test -v 2
```

Run tests for a single app (for example, `enquiries`):

```bash
python manage.py test enquiries -v 2
```

---

## 20. Git Setup and Version Control

The project is initialized with Git on branch `master`, with [`.gitignore`](.gitignore) excluding `.venv/`, `__pycache__/`, `.env`, local SQLite files, `media/`, and `staticfiles/`.

1. Check repository status and commit history:
   ```bash
   git status
   git log --oneline
   ```
2. Configure your Git author identity (if not already configured):
   ```bash
   git config --global user.name "Your Full Name"
   git config --global user.email "your.email@example.com"
   ```
3. Before committing any changes, always double-check that `.env` and database credentials are **not** tracked:
   ```bash
   git status
   ```
4. To connect and push to a new GitHub repository:
   ```bash
   git remote add origin https://github.com/<your-username>/placement-enquiry-system.git
   git branch -M main
   git push -u origin main
   ```

---

## 21. Production Configuration Notes

Local development uses `config/settings.py` with `DEBUG=True` from `.env`. Before deploying to a production server:

1. **Use Production Settings (`config/settings_prod.py`) or set `DEBUG=False`:**
   - Run with `DJANGO_SETTINGS_MODULE=config.settings_prod` (or set `DEBUG=False` in `.env`).
   - When `DEBUG=False`, [`config/settings.py`](config/settings.py) enforces a non-default `SECRET_KEY` and a populated `ALLOWED_HOSTS`, and activates HTTPS security settings (`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_SSL_REDIRECT`, and HSTS).
2. **Update `.env` for Production (do not commit `.env`):**
   - `SECRET_KEY`: Generate a strong 50+ character random key.
   - `ALLOWED_HOSTS`: Set your production domain/server IP (e.g., `tnp.college.edu`).
   - `CSRF_TRUSTED_ORIGINS`: Set trusted HTTPS origins (e.g., `https://tnp.college.edu`).
   - `DB_ENGINE=postgresql`: Use PostgreSQL 15 with strong credentials.
   - `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`: Configure `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, and `EMAIL_USE_TLS=True` for password reset emails.
3. **Collect Static Files & Serve Media:**
   ```bash
   python manage.py collectstatic --noinput
   ```
   Configure your web server (e.g., Nginx) to serve `/static/` from `staticfiles/` and `/media/` from `media/`, and run Django with WSGI (`config.wsgi:application`) via Gunicorn or Waitress.
4. **Run Django Deployment Check:**
   ```bash
   python manage.py check --deploy --settings=config.settings_prod
   ```

---

## 22. Common Errors and Troubleshooting

- **`.venv` Python executable not found or Access Denied**:
  - Check `.venv/pyvenv.cfg` to verify the base Python path exists. If the base Python installation moved, delete `.venv` and recreate it with `python -m venv .venv`, then run `pip install -r requirements.txt`.
- **PostgreSQL `Connection refused` on port `5432`**:
  - Ensure the PostgreSQL 15 service is installed and running, and verify `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` in `.env`. To work locally without PostgreSQL, set `DB_ENGINE=sqlite` in `.env`.
- **`DisallowedHost` error when opening the site**:
  - Add your host/IP to `ALLOWED_HOSTS` in `.env` (for example `ALLOWED_HOSTS=127.0.0.1,localhost`).
- **Password reset emails do not arrive in an inbox**:
  - By default `EMAIL_BACKEND` is `django.core.mail.backends.console.EmailBackend`, so reset emails print directly to the terminal running `runserver`. Configure an SMTP backend in `.env` for real email delivery.
- **Media/uploaded images or attachments not loading in local development**:
  - Ensure `DEBUG=True` in `.env` so Django serves `MEDIA_URL` (`/media/`) via `config/urls.py`.
