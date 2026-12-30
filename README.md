# ReliefMatch

ReliefMatch connects community need posts with NGO relief stock. Feed and Map are the top-level workspace views; the profile menu opens Needs, Stock, and Matches. The interactive map clusters needs and help centres, while explainable match suggestions compare eligible stock against each need.

## Run locally on Windows PowerShell

### Backend

```powershell
cd F:\Coding\Hackathon\ReliefMatch\backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Backend runs at `http://127.0.0.1:8000`. The REST API root is `/api/`; its health endpoint is `/api/health/`.

### Frontend

Open another PowerShell terminal:

```powershell
cd F:\Coding\Hackathon\ReliefMatch\frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open the local Vite URL, normally `http://localhost:5173`.

## Account setup and NGO verification

Users can create Volunteer or NGO accounts from `/register`. Sign in at `/login` with the registered email and password. Admin accounts are created with `createsuperuser`; the Django admin is at `/admin/`. Admins can review an NGO profile and mark `is_verified` before the NGO can add or edit stock.

Account API:

| Method and path | Access | Purpose |
| --- | --- | --- |
| `POST /api/auth/register/` | Public | Create a Volunteer or NGO account |
| `POST /api/auth/token/` | Public | Obtain JWT access and refresh tokens; username is the account email |
| `POST /api/auth/token/refresh/` | Public | Refresh an access token |
| `GET /api/accounts/me/` | Signed in | View the current account |
| `GET /api/accounts/` | Admin | List accounts |
| `DELETE /api/accounts/{id}/` | Account owner or admin | Delete an account with no protected relief records |

Account deletion returns `409 Conflict` when needs or stock still reference that account. This protects relief records from being orphaned.

## Needs and stock APIs

- `/api/needs/`: authenticated users can read. Volunteers and admins can create; the owner or an admin can update or delete. Includes separate `quantity` (relief amount) and `people_affected` (people at risk) fields. Supports `category`, `status`, `urgency`, and `district` query filters, plus text search. Categories include food, water, medicine/health, shelter, clothing, and other. Create responses include possible same-category, same-district title matches as duplicate hints; users still need to review them.
- `/api/needs/{id}/interest/`: POST with `{"state":"interested"}` or `{"state":"going"}`; DELETE removes the current user's response. `/api/needs/{id}/interests/` lists people and states.
- `/dashboard` is the community feed. `/activity` lists the signed-in user's Interested, Going, and Helped responses with the latest response time.
- `/api/needs/{id}/comments/`: GET or POST with `{"body":"..."}`. `/api/needs/{id}/media/` accepts multipart image uploads up to 8 MB. The owner or an admin can POST `/api/needs/{id}/resolve/` to confirm a need as solved.
- `/api/needs/smart-search/?q=...`: Gemini query parsing when `GEMINI_API_KEY` is configured, with Bangla/English local parsing fallback.
- `/api/stock/`: signed-in users can read listed stock. Verified NGO accounts and admins can create, update, or delete. Fields include category, quantity, unit, expiry, location, and coordinates. `available_quantity` is quantity minus reserved quantity; quantity cannot be lowered below reserved stock.
- `/api/matches/?need_id={id}`: returns read-only, explainable suggestions from verified NGO stock. Current score weights quantity coverage (35%), distance (30%), urgency (20%), and expiry (15%). Expired or unavailable stock is omitted. Suggestions do not reserve stock or accept a handoff.
- `/api/config/map/`: returns the configured tile URL, attribution, and optional public map link from `backend/.env`.
- `/api/config/reverse-geocode/?lat={lat}&lon={lon}`: resolves a selected map pin into a place, district, and upazila using OpenStreetMap Nominatim. Results are cached and requests are rate limited; place names can still be corrected in the form.
- `/api/health/`: public API status.

Delivery routes remain placeholders. Split allocation, stock reservation, accepting a match, and receiver confirmation are not implemented yet.

## Project layout

```text
backend/
  api/          API root, health, map configuration, and route registration
  accounts/     registration, JWT account endpoints, role profile, admin review
  needs/        need model, CRUD API, filters, duplicate hints
  inventory/    stock model, CRUD API, availability and expiry fields
  matching/     explainable, read-only donor suggestions
  deliveries/   reserved for handoff and receiver confirmation
  config/       Django settings and project URLs
frontend/src/
  app/          route definitions
  components/   layout, shared UI, tables, status components
  contexts/     authentication state
  hooks/        reusable API health and resource hooks
  lib/          shared API client and JWT refresh handling
  pages/        landing, login, registration, dashboard, needs, stock, matches, map, activity, docs
```

AI does not need a separate Django app yet. Search intent parsing lives in `needs/services/smart_search.py`; keep need extraction there and scoring/allocation services in `matching`. A separate AI app only becomes useful if provider administration, job history, or independent AI endpoints are needed.

## Environment and map settings

`backend/.env.example` lists the local settings. Copy it to `.env` and paste map settings there:

```dotenv
MAP_TILE_URL=https://tile.openstreetmap.org/{z}/{x}/{y}.png
MAP_ATTRIBUTION=© OpenStreetMap contributors
MAP_PUBLIC_LINK=
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.8-flash
```

The tile URL and attribution are returned by the public map-config endpoint for the browser map. The frontend uses Leaflet for map interactions and OpenStreetMap for the tile layer; keep OSM attribution visible and follow the [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/). Reverse geocoding uses Nominatim with app identification, caching, and a request limit; follow the [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/). Do not put private credentials in a URL that the frontend will display.

## Third-party and AI disclosure

Libraries and services used: Django, Django REST Framework, django-cors-headers, SimpleJWT, python-dotenv, Pillow, Google GenAI SDK, React, React Router, Vite, Leaflet, React Leaflet, React Leaflet Cluster, OpenStreetMap tiles, and Nominatim reverse geocoding. Gemini search is optional and runs only when a server-side key is configured; no key is bundled. Update this README and the public `/docs` page when another library, dataset, AI provider, or simulated feature is added.
