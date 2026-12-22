# AgriMind AI

AgriMind AI is a phased agriculture ERP application for farm owners, managers, employees, and agricultural officers. Phase 1 provides a Django REST API, SQLite persistence, and a React web interface for core farm operations. Advanced AI features are intentionally deferred.

## Architecture

- `backend/`: Django project, custom user model, ERP domain models, admin, authenticated REST API, and tests.
- `frontend/web/`: React 19 and Vite application. A shared API service calls Django through the Vite `/api` proxy.
- `frontend/mobile/`: reserved for a later Flutter phase. Flutter is not required to run Phase 1.
- `ai_engine/`: reserved directories only; no AI functionality is implemented.
- `documentation/ARCHITECTURE.md`: current structure and Mermaid diagrams.

The React app uses a shared records page for farmers, farms/fields, crops/cycles, inventory, suppliers, employees, harvest/sales, soil tests, and finance. It fetches live API responses and has loading, empty, and error states. Dashboard totals are calculated from API results.

## Prerequisites

- Windows PowerShell (commands below use `npm.cmd` where applicable)
- Python 3.10+
- Node.js and npm
- Flutter SDK is deferred and not needed for web/backend development

## Backend setup

From the repository root:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "Django>=5.2,<6" djangorestframework
```

The project uses SQLite at `backend/db.sqlite3`; MySQL is not required. From `backend/`:

```powershell
python manage.py migrate
python manage.py check
python manage.py runserver 127.0.0.1:8000
```

Django admin: `http://127.0.0.1:8000/admin/`.

## Environment configuration

Django currently uses local development settings (`DEBUG=True` and the generated development secret). Do not deploy these settings publicly. Before deployment, move the secret key and debug/host configuration to environment variables and set production hosts/security options. No production environment file is included yet.

## Frontend setup

From the repository root, start another PowerShell terminal after starting Django:

```powershell
cd frontend\web
npm.cmd install
npm.cmd run dev
```

Open `http://127.0.0.1:5173/`. Vite proxies `/api` requests to `http://127.0.0.1:8000`, so run both servers for login and data operations. Build the production bundle with:

```powershell
npm.cmd run build
```

## Authentication and roles

Registration creates a Farmer account. The web app stores the entered credentials in `sessionStorage` and sends Django HTTP Basic authentication on API requests. A refresh in the same browser tab retains the session credentials; signing out clears them. Invalid/expired credentials return the user to the sign-in screen after the profile request fails.

The API permission policy grants Admin full access, Farm Managers and Farmers access within managed/owned farms, Agricultural Officers read-only access, and denies Employee access because the current Employee model has no user relationship. Global crop catalogue changes are available to authenticated managers/farmers and admins. This is a development implementation and has not had a production security review.

## API overview

All routes are prefixed `/api/v1/` and business APIs require authentication:

- Authentication: `/auth/register/`, `/auth/login/`, `/auth/logout/`
- Safe current-user profile: `/users/`
- ERP resources: `/farmers/`, `/farms/`, `/fields/`, `/crops/`, `/crop-cycles/`, `/soil-tests/`, `/inventory/`, `/suppliers/`, `/employees/`, `/harvests/`, `/sales/`, `/finance/`

DRF uses page-number pagination (25 records per page). Ownership fields are assigned server-side where applicable, and related farm IDs are checked by serializers.

## Tests and verification

From `backend/`:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test apps.core
```

From `frontend/web/`:

```powershell
npm.cmd run build
```

Latest observed verification: Django check passed; migration dry-run reported no changes; 22 backend tests passed; Vite production build passed with 18 modules transformed. The security suite covers critical role/ownership paths but is not an exhaustive role-by-module-by-operation matrix. Browser-based end-to-end verification has not been completed.

## Current limitations

- Flutter is deferred; the mobile folder is not an implemented app.
- Employee ERP access remains denied until Employee is linked to a user and an explicit access policy is defined.
- The web app uses generic ID inputs for related records and does not yet provide picker controls.
- React pages have a shared create/edit/delete flow, but not every CRUD action has been individually browser-tested against live Django data.
- Production secret management, deployment configuration, and browser end-to-end tests remain future work.
- No advanced AI features are included in Phase 1.
