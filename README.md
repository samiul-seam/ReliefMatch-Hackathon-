# ReliefMatch

ReliefMatch is a Django and React platform for community emergency requests, verified NGO inventory, explainable matching, volunteer operations, notifications, and a location-aware coordination map. It uses the existing SQLite architecture by default and does not seed fake production records.

## Local setup

### Backend (Windows PowerShell)

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The API is available at `http://127.0.0.1:8000/api/`. Django admin is at `/admin/`.

### Frontend

In another terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Vite normally serves the app at `http://localhost:5173`. `VITE_API_BASE_URL` defaults to `http://127.0.0.1:8000/api`.

## Environment configuration

Backend settings are read from `backend/.env` and the file is ignored by Git. Keep credentials out of source control.

- `SECRET_KEY`: required when `DEBUG=False`; the development fallback is not suitable for deployment.
- `DEBUG`: use `False` in a production deployment.
- `LOG_LEVEL`: backend console log level, default `INFO`.
- `ALLOWED_HOSTS`: comma-separated Django host names.
- `CORS_ALLOWED_ORIGINS`: comma-separated trusted browser origins.
- `DATABASE_URL`: optional PostgreSQL URL from Neon. When non-empty, Django uses PostgreSQL with SSL; when empty, local development falls back to SQLite. Keep the URL private in `backend/.env` and never commit it. A pooled Neon connection URL is recommended for the app server.
- `MAP_TILE_URL`, `MAP_ATTRIBUTION`, `MAP_PUBLIC_LINK`: public map display settings. Keep OpenStreetMap attribution visible and follow its tile policy.
- `AI_API_KEY_1` through `AI_API_KEY_5`: configure two to five non-empty keys for rotation. Keys are only read by Django. If no numbered keys are configured, the prior single `GEMINI_API_KEY` setting remains supported for backward compatibility. One numbered key by itself is treated as incomplete rotation configuration and uses local/manual fallback.
- `AI_MAX_ATTEMPTS`, `AI_KEY_COOLDOWN_SECONDS`, `AI_RETRY_BASE_SECONDS`, `AI_RETRY_MAX_SECONDS`: bounded retry, per-key cooldown, and capped exponential backoff controls.
- `GEMINI_API_KEY`: legacy single-key compatibility setting. The assistant uses Gemini only to extract search intent; database results and response facts are assembled by the backend. Without usable keys, local Bengali/English parsing is used.
- `GEMINI_MODEL`: server-side model name, default `gemini-3.8-flash`.
- `VITE_API_BASE_URL`: frontend API base URL, configured in `frontend/.env.local`.

The app uses Django's local-memory cache by default for reverse geocoding and throttling. For multiple production workers, configure a shared cache backend and production database separately.
After pasting a PostgreSQL URL into `backend/.env`, run `python manage.py migrate` from `backend/` to create the tables in that database.
Security-relevant request, verification, reservation, and operation state changes are logged without request text or contact details. Configure `LOG_LEVEL` for the backend console logger and connect it to deployment monitoring.

## Roles and workflows

- **Community member:** register, submit an emergency request with category, urgency, quantity, affected people, and location details; track request status and receive updates. Sharing precise coordinates is optional and requires an explicit checkbox in the form.
- **Volunteer:** maintain skills, preferred areas, and availability; accept available tasks; update task progress and report completion.
- **NGO:** register for administrator verification, maintain inventory once verified, review explainable matches, accept or decline stock matches, and track operations.
- **Administrator:** review or reject pending reports, verify NGOs, assign volunteers, view all operations, and manage accounts.

Request statuses are `pending`, `verified`, `assigned`, `in_progress`, `resolved`, and `rejected`. Only administrators can verify or reject reports. Matching requires the same category and unit and only uses verified NGO stock. Allocation reserves stock in a database transaction. Completing an operation deducts the reserved quantity from inventory; a request is resolved when completed deliveries cover its requested quantity. Submitting a request does not guarantee immediate rescue.

## Labeled demo data

`python manage.py seed_demo_data --password "<demo-only-password>" --dry-run` previews a repeatable, transaction-rolled-back demo seed. Remove `--dry-run` to create or refresh the sample accounts and records. Every sample is labeled `DEMO`, uses `.test` email addresses, and spans roughly the last month. This command does not delete non-demo data. Use the same password argument for the demo accounts; never reuse it for real users.

Precise request coordinates are returned to the owner and administrators before verification. The map shows only verified requests and rounds shared coordinates to roughly kilometre precision. An NGO or volunteer receives a request's precise coordinates only after joining its operation. NGO inventory listings shown to other users come from verified organizations. Volunteer profile fields are returned only to the account owner and administrators; task viewers see a volunteer name only where the assignment is available to them.

## API overview

All routes below are prefixed with `/api/`. JWT access tokens are supplied as `Authorization: Bearer <token>`.

| Route | Purpose |
| --- | --- |
| `POST /auth/register/`, `POST /auth/token/`, `POST /auth/token/refresh/` | Registration and JWT authentication |
| `GET /accounts/me/`, `PATCH /accounts/profile/` | Read account and update volunteer profile fields |
| `POST /needs/`, `GET /needs/` | Submit and list emergency reports |
| `POST /needs/{id}/verify/`, `POST /needs/{id}/reject/` | Admin report review |
| `GET /matches/?need_id={id}`, `POST /matches/{stock_id}/accept/` | Explainable match suggestions and NGO stock reservation |
| `GET /deliveries/`, `POST /deliveries/{id}/accept/` | View eligible operations and accept an available volunteer task |
| `POST /deliveries/{id}/assign-volunteer/`, `POST /deliveries/{id}/status/` | Admin assignment and authorized task progress updates |
| `GET /notifications/`, `POST /notifications/{id}/read/`, `POST /notifications/read-all/` | Per-account notification history and read state |
| `GET /analytics/summary/` | Database-backed platform and regional totals |
| `POST /assistant/` | Bengali/English assistant grounded in verified requests and eligible stock |
| `GET /config/map/`, `GET /config/reverse-geocode/` | Leaflet settings and OpenStreetMap Nominatim lookup |
| `GET /health/` | API health check |

Notifications use 20-second browser polling. Django Channels is not installed. The matching score is deterministic and explainable; AI does not allocate resources. Matching uses category, available quantity, district/distance, urgency, and expiry. NGO acceptance is required before stock is reserved. Analytics count completed delivery records and available stock records, avoiding a misleading sum across unlike units.

## Migrations, tests, and build

```powershell
cd backend
python manage.py migrate
python manage.py test
python manage.py makemigrations --check --dry-run
```

```powershell
cd frontend
npm run build
```

The tests cover community registration and authentication, request submission and verification permissions, NGO reservation, volunteer assignment acceptance, operation completion, and inventory deduction.

## Operational notes and limits

- Gemini is optional. The backend rotates among configured keys after rate limits, temporary provider failures, or rejected credentials. Failed keys cool down, attempts and backoff are bounded, and logs include key slot numbers but never secret values. If every key is unavailable or cooldown-blocked, search falls back to local parsing. All listed availability is still selected from current database records.
- The app currently uses SQLite by default. Evaluate a managed database, shared cache, backups, and monitoring before production use.
- Notifications are polling-based and may arrive up to 20 seconds after a change.
- OSM/Nominatim availability and usage policies apply; geocoding can fail, and users may correct location labels manually.
- No rescue guarantee, emergency contact directory, disaster-area dataset, testimonials, or fabricated live counts are included.
