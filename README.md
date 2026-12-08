# STUDLIFE

**Learn smarter. Create better. Achieve more.**

STUDLIFE is a full-stack student productivity, learning, education, and career development platform. The repository contains a React frontend and a Django REST API backend.

## Tech stack

- **Frontend:** React 18, React Router, Redux Toolkit, Bootstrap 5, Axios, Chart.js, Webpack 5
- **Backend:** Python, Django, Django REST Framework, SimpleJWT
- **Database:** SQLite for local development (default); PostgreSQL supported for deployment
- **Testing:** Jest / React Testing Library and pytest / pytest-django

## Repository structure

```text
studlife-app/
├── backend/              # Django project, apps, migrations, tests
│   ├── config/
│   ├── apps/
│   ├── requirements/
│   └── tests/
├── frontend/             # React application
│   ├── public/
│   ├── src/
│   └── webpack/
├── docs/                 # Architecture, API, database and deployment docs
├── scripts/              # Deployment and operations scripts
├── .env.example          # Safe environment-variable template
└── .gitignore
```

## Prerequisites

- Python 3.11+ (use a version supported by the pinned dependencies)
- Node.js 20 LTS or newer and npm
- Git (optional for local execution, required to push to GitHub)

## Run locally (Windows PowerShell)

### 1. Configure environment

From the repository root:

```powershell
Copy-Item .env.example .env
```

The example config uses SQLite and the Django console email backend, so PostgreSQL and an email service are not required for local development. Never commit your real `.env` file.

### 2. Install and start the backend

```powershell
py -3 -m venv backend/.venv
.\backend\.venv\Scripts\Activate.ps1
pip install -r backend/requirements/dev.txt
python backend/manage.py migrate
python backend/manage.py seed_demo
python backend/manage.py runserver 8000
```

Backend API: `http://127.0.0.1:8000/api/v1/`

### 3. Install and start the frontend

Open a second terminal in the repository root:

```powershell
cd frontend
npm ci
npm start
```

Open `http://localhost:3000`.

### macOS / Linux quick start

```bash
cp .env.example .env
python3 -m venv backend/.venv
source backend/.venv/bin/activate
pip install -r backend/requirements/dev.txt
python backend/manage.py migrate
python backend/manage.py seed_demo
python backend/manage.py runserver 8000
```

In a second terminal:

```bash
cd frontend
npm ci
npm start
```

## Demo accounts

The `seed_demo` command creates local demonstration accounts. The seeded demo password is `DemoPass!2026` for these accounts:

- Student: `student@studlife.demo`
- Teacher: `teacher@studlife.demo`
- Institution Admin: `instadmin@studlife.demo`
- Super Admin: `superadmin@studlife.demo`

**Demo credentials are for local testing only. Do not use them in production or expose a publicly deployed demo with these credentials. Change or remove seeded accounts before deployment.**

## Tests and production build

Backend tests (from repository root, with the backend virtual environment active):

```bash
pytest backend/tests/
```

Frontend tests and production build:

```bash
cd frontend
npm test -- --watchAll=false
npm run build
```

## Environment and security notes

- `.env.example` contains placeholders only. Copy it to `.env` and set your own values.
- `.env`, database files, uploaded media, virtual environments, and dependency folders are excluded by `.gitignore`.
- Set a strong unique `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, correct `DJANGO_ALLOWED_HOSTS`, database credentials, and HTTPS settings before production deployment.
- Optional AI integration is disabled by default (`AI_PROVIDER=none`); the application can be developed locally without a paid AI API.
- Never commit API keys, passwords, private certificates, production data, or real user uploads.

## Documentation

- [Architecture Overview](docs/architecture/overview.md)
- [Database Schema](docs/database/schema.md)
- [API Reference](docs/api/reference.md)
- [Deployment Guide](docs/deployment/guide.md)
- [Testing & Known Limitations](docs/testing/verification.md)

## License

No license file was included in the supplied project. Add a license only after choosing the terms under which you want others to use the code.
