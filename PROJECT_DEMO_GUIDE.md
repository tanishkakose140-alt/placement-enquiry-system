# Placement Enquiry System — Project Demonstration Guide

## 1. Project Introduction

The **Placement Enquiry System** is a full-stack web application built with **Django 4.2**, **PostgreSQL 15** (with SQLite fallback), **Bootstrap 5.3**, and **JavaScript** for a college **Training & Placement (T&P) Cell**. It provides a single verified portal where students can explore campus placement drives, verify their eligibility automatically, read official announcements, and submit trackable enquiries directly to T&P Coordinators.

---

## 2. Problem Statement

In many colleges, campus placement communication is fragmented across WhatsApp/Telegram groups, noticeboards, and informal emails:

* Important drive deadlines, CGPA cutoffs, and branch rules get buried or missed.
* Students repeatedly ask the same eligibility, schedule, and document questions without knowing whether anyone has seen or answered them.
* T&P Coordinators have no structured inbox, audit history, or analytics to track unresolved student queries.

---

## 3. Proposed Solution

The **Placement Enquiry System** replaces ad-hoc messaging with a centralized, role-based web portal:

* **Verified Drive Listings & Live Eligibility Engine:** Students immediately see whether they are **Eligible**, **Not Eligible** (with exact reasons), or have an **Incomplete Profile** for every drive.
* **Structured Enquiry Resolution:** Every student query receives a unique tracking ID (`ENQ-YYYY-NNNN`), supports validated file attachments, and moves transparently through **Submitted → Under Review → Resolved** with automatic student notifications.
* **Dedicated Coordinator Panel:** Coordinators publish drives, manage student records, respond to enquiries in one queue, broadcast announcements, and inspect real-time portal analytics.

---

## 4. Main Features

* **Dual-Role Authentication & RBAC:** Separate Student and T&P Coordinator logins supporting email or username/enrollment number, password reset workflow, POST-only logout, and strict decorator-enforced access control (`@student_required`, `@coordinator_required`).
* **Placement Drive Management & Filtering:** Search by company/role/skill, filter by branch, CGPA cutoff, minimum package (LPA), and status, plus coordinator CRUD and archive/restore controls.
* **Trackable Enquiries & Audit Trail:** Categorized enquiries optionally linked to a placement drive, attachment validation (`.pdf`, `.png`, `.jpg`, `.jpeg`, `.doc`, `.docx` up to 5 MB), coordinator reply threads, and `EnquiryStatusHistory` logs.
* **Official Announcements & In-App Notifications:** Public notice board with keyword/category filters and automated student notifications for enquiry replies, status updates, and important announcements.
* **Dashboards & Analytics:** Personalized Student Dashboard, Coordinator Dashboard, searchable Student Directory, and database-aggregated Reports.

---

## 5. Technology Stack

| Layer | Technology |
|---|---|
| **Backend Framework** | Python, Django 4.2 (`Django>=4.2,<4.3`) |
| **Primary Database** | PostgreSQL 15 (`psycopg2-binary`) |
| **Local Fallback DB** | SQLite 3 |
| **Frontend** | Django Templates (HTML5), Bootstrap 5.3.3, Bootstrap Icons, CSS3, Vanilla JavaScript |
| **Media & Env Config** | Pillow (`ImageField` validation), `python-dotenv` |

---

## 6. Database Overview

Core relational tables managed via Django ORM and migrations:

* `auth_user` & `auth_group` — Built-in Django authentication with `Student` and `Coordinator` groups.
* `accounts_studentprofile` — One-to-one student academic profile (`enrollment_number`, `branch`, `semester`, `cgpa`, `active_backlogs`, `contact_number`).
* `placements_placementdrive` — Company drive details, CTC, branch rules (`all_branches`, `eligible_branches`), `min_cgpa`, `max_backlogs_allowed`, dates, status (`UPCOMING`, `OPEN`, `CLOSED`), and `is_archived`.
* `enquiries_enquiry` — Student enquiries with auto-generated `enquiry_id` (`ENQ-YYYY-NNNN`), category, optional `placement_drive` FK, attachment, and status (`SUBMITTED`, `UNDER_REVIEW`, `RESOLVED`).
* `enquiries_enquiryresponse` — Coordinator responses linked to an `Enquiry` and responder `User`.
* `enquiries_enquirystatushistory` — Immutable audit log recording `old_status`, `new_status`, `changed_by`, `note`, and timestamp.
* `announcements_announcement` — Official notices with category, optional `related_drive`, `is_important`, and `is_active`.
* `notifications_notification` — Per-user read/unread alerts linked to enquiries or announcements.

---

## 7. Explanation of All Six Django Applications

1. **`accounts`**: Student registration, email-or-username authentication backend (`EmailOrUsernameBackend`), separate Student/Coordinator login views, password reset views, student profile editing (with read-only enrollment number), role context processor, and `@student_required` / `@coordinator_required` permission decorators.
2. **`placements`**: `PlacementDrive` model, company logo validation, `check_student_eligibility()` engine, public drive browsing/search/filtering/sorting, drive detail view, and coordinator drive create/edit/archive/delete workflows.
3. **`enquiries`**: `Enquiry`, `EnquiryResponse`, and `EnquiryStatusHistory` models, attachment validation, unique `ENQ-YYYY-NNNN` ID generation, student enquiry submission/list/detail tracking, and coordinator queue/reply/status update views.
4. **`announcements`**: `Announcement` model, public announcement board with keyword/category filtering, and coordinator create/edit/delete management (auto-notifying students when `is_important` and `is_active`).
5. **`notifications`**: `Notification` model, `services.py` helpers for creating enquiry/announcement alerts, `notification_context` processor (for navbar & sidebar unread badges), and mark-read / mark-all-read endpoints.
6. **`dashboard`**: Public homepage (`/`), post-login role router (`/dashboard/`), Student Dashboard, Coordinator Dashboard, Coordinator Student Directory (search, filter, edit), Coordinator Reports (category/status/branch aggregations and resolution rate), and the idempotent `seed_demo_data` management command.

---

## 8. Student Workflow

1. Browse public placement drives and announcements from the homepage (`/`).
2. Log in at `/accounts/login/` (or register at `/accounts/register/`).
3. Review live metrics, upcoming drives with eligibility badges, and recent enquiries on `/dashboard/student/`.
4. Open `/placements/`, filter drives, and click into a drive to inspect exact eligibility reasons.
5. Submit a categorized enquiry at `/enquiries/submit/` (optionally linked to a drive with an attachment).
6. Track progress (`Submitted → Under Review → Resolved`), coordinator replies, and audit history in `/enquiries/my/`.
7. Check unread alerts in `/notifications/` and keep CGPA/branch updated in `/accounts/profile/`.

---

## 9. Coordinator Workflow

1. Sign in at `/accounts/coordinator/login/` (student accounts are blocked from coordinator login).
2. Review overall counts and the live enquiry queue on `/dashboard/coordinator/`.
3. Publish, edit, archive/restore, or delete placement drives under `/placements/manage/`.
4. Search/filter student records and update academic status or account activation under `/dashboard/coordinator/students/`.
5. Filter enquiries by category/status under `/enquiries/manage/`, update status, and send official replies.
6. Broadcast announcements under `/announcements/manage/` and review analytics on `/dashboard/coordinator/reports/`.

---

## 10. Enquiry Resolution Workflow

1. **Submission (`SUBMITTED`):** Student submits an enquiry → unique ID (`ENQ-YYYY-NNNN`) is assigned → initial `EnquiryStatusHistory` entry is logged.
2. **Review (`UNDER_REVIEW`):** Coordinator opens the enquiry (or uses the quick status button) → status updates to `Under Review` → history entry and student `Notification` are created automatically.
3. **Resolution (`RESOLVED`):** Coordinator posts an official reply and sets status to `Resolved` → `EnquiryResponse` is saved, `resolved_at` timestamp is recorded, `EnquiryStatusHistory` is updated, and the student receives notifications for both the response and status change.

---

## 11. Security Features

* **Role-Based Access Control:** `@student_required` and `@coordinator_required` prevent cross-role access and return `403 Forbidden` (custom `403.html`) on unauthorized access.
* **Object Ownership Checks:** Students can view only their own enquiries and mark only their own notifications as read (`403`/`404` otherwise).
* **Open-Redirect Protection:** `get_safe_redirect_url()` validates `next` redirects against the request host.
* **CSRF & POST-Only State Changes:** All mutations (logout, status updates, archive/delete, mark-read) require `POST` with CSRF tokens.
* **Upload & Input Validation:** Company logos (`.png`, `.jpg`, `.jpeg`, `.webp`, max 2 MB) and enquiry attachments (`.pdf`, `.png`, `.jpg`, `.jpeg`, `.doc`, `.docx`, max 5 MB) are validated server-side; enrollment numbers are immutable for students.
* **Environment-Based Hardening:** Sensitive credentials live in `.env` (gitignored); `config/settings_prod.py` enforces `DEBUG=False`, non-default `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, HTTPS cookies, and HSTS.

---

## 12. Testing Summary

Automated Django unit and integration tests cover all six apps (`accounts`, `placements`, `enquiries`, `announcements`, `notifications`, `dashboard`):

* **27 automated tests** verify registration, duplicate email/enrollment rejection, email-or-username login, role access restrictions, password reset flow, placement drive CRUD/archiving, eligibility calculations, exact branch filtering, `ENQ-YYYY-NNNN` generation, enquiry ownership isolation, coordinator replies/status history, notification generation & unread counts, announcement permissions, dashboard metrics/reports, and idempotency of `seed_demo_data`.
* System checks (`manage.py check`), production deploy checks (`manage.py check --deploy --settings=config.settings_prod`), and migration checks (`manage.py makemigrations --check --dry-run`) all pass cleanly.

---

## 13. Instructions for Demonstrating the Project

### Pre-Demo Checklist
1. Ensure PostgreSQL is running (or set `DB_ENGINE=sqlite` in `.env`).
2. Activate the virtual environment and start the server:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   python manage.py check
   python manage.py runserver
   ```
3. Have these **demo credentials** ready (populated by `python manage.py seed_demo_data`):
   * **Coordinator:** Username `coordinator_demo` / Email `coordinator@college.edu` / Password `Coord@12345`
   * **Eligible CSE Student (CGPA 8.65, 0 backlogs):** Email `aarav.demo@college.edu` / Password `Student@12345`
   * **Partially Eligible ECE Student (CGPA 6.20, 1 backlog):** Email `rohan.demo@college.edu` / Password `Student@12345`

### Recommended Live Demonstration Sequence
1. **Homepage (`/`):** Show the navy-and-light-blue theme, live statistics card (active drives, open drives, registered students, resolved enquiries), latest drives, and notice board.
2. **Public Placement Drives (`/placements/`):** Demonstrate keyword search and branch/CGPA/package filters while logged out.
3. **Student Login (`/accounts/login/`):** Sign in as **Aarav Sharma** (`aarav.demo@college.edu`).
4. **Student Dashboard (`/dashboard/student/`):** Highlight personalized metrics, live eligibility badges on recent drives, and recent enquiries table.
5. **Eligibility Engine (`/placements/<id>/`):** Open a drive to show **Eligible** reasoning (optionally compare later with **Rohan Mehta** to show **Not Eligible** reasons).
6. **Submit & Track Enquiry (`/enquiries/submit/`):** Submit a sample enquiry linked to a drive, point out the generated `ENQ-YYYY-NNNN` ID, and show the 3-step visual progress bar and Status History.
7. **Security Demo:** Attempt to visit `/dashboard/coordinator/` as the student to demonstrate the `403 Access Denied` protection, then log out.
8. **Coordinator Login (`/accounts/coordinator/login/`):** Sign in as `coordinator_demo` (`Coord@12345`) and show `/dashboard/coordinator/`.
9. **Enquiry Resolution (`/enquiries/manage/`):** Filter enquiries, open the newly submitted enquiry, mark it **Under Review** or **Resolved**, and send a coordinator reply.
10. **Manage Drives & Announcements (`/placements/manage/`, `/announcements/manage/`):** Show drive creation/editing/archiving and publish an important announcement.
11. **Student Directory & Reports (`/dashboard/coordinator/students/`, `/dashboard/coordinator/reports/`):** Show student profile lookup and live aggregated analytics (resolution rate, category/status/branch breakdowns).
12. **Close the Loop (Student Notifications):** Log back in as **Aarav Sharma**, show the unread notification badge increment in the navbar/sidebar, open `/notifications/`, click **Open** to mark it read and view the coordinator's reply on the enquiry detail page.
