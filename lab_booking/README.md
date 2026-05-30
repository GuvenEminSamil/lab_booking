# Lab Equipment Booking System

A Django application where researchers and students browse lab equipment
(microscopes, centrifuges, 3D printers, …) and book time slots. Lab admins
manage the catalog, approve/reject bookings, and mark equipment as under
maintenance. Users receive email confirmations and a 24-hour reminder before
their slot.

## Features

- **Equipment catalog** with photos and descriptions (`ImageField` +
  `django-storages`, local or S3).
- **Time-slot booking with conflict detection** enforced in the model
  (`Booking.clean()`) and the API serializer (overlap, max-duration and
  end-after-start checks).
- **User roles** — student, researcher, lab admin (custom `AUTH_USER_MODEL`).
- **Booking status flow** — `pending → approved / rejected → completed`
  (plus `cancelled`).
- **REST API** for equipment and bookings (Django REST Framework).
- **Email confirmation + 24 h reminder** via Celery & Celery Beat.
- **Filtering** by equipment type, status and availability date
  (`django-filter` for the API, equivalent filters on the web catalog).

## Tech stack

Django ORM · Django Auth · Django REST Framework · django-filter ·
django-storages (S3/local) · Celery + Celery Beat · Redis · SMTP email.

## Project layout

```
lab_booking/                 # repo root (this file, requirements.txt, .env.example)
└── lab_booking/             # Django project root (manage.py lives here)
    ├── accounts/            # custom User model + auth views
    ├── equipment/           # catalog, categories, filters, seed_data command
    ├── bookings/            # bookings, conflict detection, Celery tasks
    └── lab_booking/         # settings, urls, celery app
```

## Setup

```bash
# 1. Create / activate a virtualenv, then install deps
pip install -r requirements.txt

# 2. (optional) configure environment
cp .env.example .env        # edit as needed — defaults work out of the box

cd lab_booking

# 3. Apply migrations
python manage.py migrate

# 4. Load demo data (users + catalog)
python manage.py seed_data

# 5. Run the dev server
python manage.py runserver
```

Open http://127.0.0.1:8000/.

### Demo accounts (created by `seed_data`)

| Username     | Role       | Password      |
|--------------|------------|---------------|
| `admin`      | Lab Admin  | `password123` |
| `researcher` | Researcher | `password123` |
| `student`    | Student    | `password123` |

`admin` is also a Django superuser, so it can reach `/admin/`.

## Background tasks (Celery)

Email confirmations, status-update emails and the hourly 24 h-reminder sweep
run as Celery tasks. They need a running Redis broker. In two extra terminals
(from the `lab_booking/` project directory):

```bash
# worker — processes confirmation / status / reminder emails
celery -A lab_booking worker -l info

# beat — schedules the hourly reminder sweep (bookings.tasks.send_24h_reminders)
celery -A lab_booking beat -l info
```

By default `EMAIL_BACKEND` is the **console backend**, so emails are printed to
the worker's terminal — no SMTP credentials required for development. Set the
SMTP variables in `.env` to send real mail.

Without Redis, set `CELERY_TASK_ALWAYS_EAGER=True` to run tasks inline
(emails still print to the console). This is what the test suite uses.

## REST API

Browsable at `/api/` (session auth via `/api-auth/login/`).

| Endpoint                              | Notes                                  |
|---------------------------------------|----------------------------------------|
| `GET/POST /api/equipment/`            | Catalog. Write requires Lab Admin.     |
| `GET /api/equipment/?category=&name=&status=&available_on=` | Filters. |
| `GET/POST /api/categories/`           | Categories. Write requires Lab Admin.  |
| `GET/POST /api/bookings/`             | Users see their own; admins see all.   |
| `POST /api/bookings/{id}/update_status/` | Approve/reject/complete (Lab Admin). |
| `POST /api/bookings/{id}/cancel/`     | Cancel your own pending/approved slot. |

## Tests

```bash
cd lab_booking
CELERY_TASK_ALWAYS_EAGER=True python manage.py test
```

Covers conflict detection, max-duration / ordering validation, API
permissions per role, equipment filtering, and role-aware registration.
