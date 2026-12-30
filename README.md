
# Mezban Manpower — Recruitment Platform

A full-stack recruitment app for a manpower agency. Applicants browse overseas job openings and apply from their phone. Recruiters post jobs and move candidates through the hiring pipeline, and an admin approves listings before they go public.

**Built by [Shamla K P](https://linkedin.com/in/shamla-k-p)** · Django · Django REST Framework · Flutter · Firebase · PythonAnywhere

## 🔗 Live Demo

| | Link |
|---|---|
| **Web app (Flutter)** | https://hirehubpro-52262.web.app |
| **API (Django)** | https://shamlashammu.pythonanywhere.com |

**Try it with the demo accounts:**

| Role | Username | Password |
|---|---|---|
| Applicant | `demo_applicant` | `<add password>` |
| Recruiter | `demo_recruiter` | `<add password>` |

> The API runs on a free PythonAnywhere plan, so the first request may take a few seconds.

## 📸 Screenshots

<!-- Replace with your own images in docs/screenshots/ -->
| Job listings | Job details | Recruiter dashboard | Application tracking |
|---|---|---|---|
| ![Jobs](docs/screenshots/jobs.png) | ![Detail](docs/screenshots/detail.png) | ![Dashboard](docs/screenshots/dashboard.png) | ![Tracking](docs/screenshots/tracking.png) |

## ✨ Features

**Applicants**
- Register with mobile-number OTP verification, log in, and reset a forgotten password
- Browse and filter job listings (location, category, destination country)
- Apply for jobs with a resume and track the application status
- Upload documents: passport, medical certificate, education certificates, visa and more
- Manage a profile with photo, skills and bio

**Recruiters**
- Create and manage multiple company profiles
- Post jobs with manpower-specific details: destination country, salary and currency, accommodation, meals, visa/medical/processing costs, ticket policy
- Review applicants and update their status through the pipeline:
  `Applied → Shortlisted → Medical → Visa → Ticket Booked → Deployed` (or `Rejected`)

**Admin**
- Web dashboard for approving or deactivating job posts
- Notifications when a recruiter adds a new custom job category
- Manage companies, jobs and users; edit global platform contact settings

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| Mobile / Web client | Flutter (Dart), Provider, Dio, flutter_secure_storage |
| Backend | Django, Django REST Framework (token authentication), django-cors-headers, WhiteNoise |
| Database | MySQL |
| Hosting | Firebase Hosting (Flutter web), PythonAnywhere (API) |
| CI | GitHub Actions |

## 🏗 Architecture

```
Flutter app (web / Android / iOS)
        │  HTTPS + Token auth (JSON, multipart uploads)
        ▼
Django REST API ── adminpanel app: users, OTP, platform settings, admin dashboard
        │        └─ moderator app: companies, jobs, applications, documents
        ▼
      MySQL
```

```
.
├── hirehub_project/      # Django backend
│   ├── adminpanel/       # custom user model, OTP, admin dashboard
│   ├── moderator/        # companies, jobs, applications, documents
│   └── hirehub_project/  # settings, root URLs
└── hirehub_ui/           # Flutter client
    └── lib/
        ├── screens/      # UI screens
        ├── providers/    # state management (auth, jobs)
        ├── services/     # API client
        ├── models/       # data models
        └── widgets/      # reusable components
```

## 🚀 Run Locally

### Backend

Requires Python 3.11+ and MySQL.

```bash
cd hirehub_project
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp ../.env.example .env            # then fill in your values
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The API is now at `http://localhost:8000`. Run the tests with `python manage.py test`.

### Frontend

Requires the [Flutter SDK](https://docs.flutter.dev/get-started/install).

```bash
cd hirehub_ui
flutter pub get
flutter run -d chrome              # or pick an emulator/device
```

Debug builds talk to `localhost:8000` (or `10.0.2.2:8000` on the Android emulator). Release builds use the hosted API. To change this, edit `getBaseUrl()` in `lib/services/api_service.dart`.

## 🔌 Main API Endpoints

| Endpoint | Purpose |
|---|---|
| `POST /adminpanel/api/send-otp/` · `verify-otp/` | Mobile OTP verification |
| `POST /adminpanel/api/login/` | Log in, returns auth token |
| `POST /api/applicant/register/` | Applicant registration |
| `GET/PATCH /api/applicant/profile/` | Applicant profile |
| `GET/POST /api/jobs/` | List and create jobs |
| `GET/POST /api/applications/` | Apply for jobs and list applications |
| `PATCH /api/applications/<id>/` | Recruiter updates application status |
| `GET/POST /api/applicant/documents/` | Applicant document uploads |
| `GET/POST/PATCH/DELETE /api/recruiter/profile/` | Company profiles |

## 🗺 Roadmap

- [ ] Real SMS provider for OTP delivery
- [ ] In-app chat between recruiters and applicants
- [ ] Push notifications for status changes
- [ ] More automated tests (API and Flutter)

##  Author

**Shamla K P**, aspiring Python developer (Django, DRF, Flutter), open to opportunities.
[LinkedIn](https://linkedin.com/in/shamla-k-p) · [GitHub](https://github.com/shamlakp)