# Smart QR

Smart QR is an internal FastAPI application-management tool for maintaining
mobile store destinations and their permanent Smart Links. Administrators can
create, find, update, and delete applications from one minimal interface, copy
their device-aware links, and download dynamically generated QR codes. Version
1.2.1 adds production hardening while retaining focused scan analytics.

## Features

- Responsive admin shell with Dashboard, Applications, Analytics, Settings,
  and About navigation
- Signed administrator sessions, scrypt password hashing, and CSRF protection
- Lightweight inventory dashboard with professional empty states
- Internal application table at `/applications`
- Create, edit, and confirmation-based delete workflows
- Case-insensitive application-name search
- One-click Smart Link copying and QR PNG downloads
- In-memory, high-error-correction PNG QR generation
- Device-aware redirects from `/d/{slug}` to Google Play or the App Store
- Failure-isolated scan recording with UTC timestamps, device, IP address,
  user agent, and optional referer
- Aggregated scan cards, per-application statistics, and CSS-only charts
- Application detail pages with the latest 20 scans
- Existing public landing pages retained at `/l/{slug}`
- Persisted company and QR defaults plus runtime About information
- Security headers, bounded pagination, health checks, and conditional QR caching
- SQLAlchemy 2.0 typed ORM with SQLite development and PostgreSQL production
- Alembic schema migrations
- Immutable, environment-driven configuration

## Architecture

The application follows a deliberately small request flow:

```text
HTTP request
    ↓
FastAPI router
    ↓
Application service
    ↓
SQLAlchemy session / focused generator
```

Routers translate HTTP input and errors. Services own lookup, device detection,
URL construction, metadata, and QR-generation decisions. The QR generator has
no database dependency.

## Requirements

- Python 3.12 or newer
- SQLite for local development
- PostgreSQL for production

## Installation

```bash
git clone <repository-url>
cd smart-qr

python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

## Environment variables

| Variable | Required in production | Default / example | Purpose |
| --- | --- | --- | --- |
| `APP_NAME` | No | `Smart QR` | FastAPI application name |
| `APP_VERSION` | No | `1.2.1` | Published API version |
| `APP_DEBUG` | No | `false` | Enables framework debug responses |
| `DEPLOYMENT_ENVIRONMENT` | No | `development` | Environment label shown on the About page |
| `DATABASE_URL` | Yes | `sqlite:///smartqr.db` | SQLAlchemy database URL |
| `PUBLIC_BASE_URL` | Yes | `https://company.com` | Canonical origin and QR destination origin |
| `COMPANY_NAME` | Yes | `Company` | Publisher name shown in metadata and UI |
| `COMPANY_LOGO_URL` | No | empty | Absolute public logo URL; a bundled fallback is used when empty |
| `ADMIN_USERNAME` | Yes | `admin` | Single administrator username |
| `ADMIN_PASSWORD_HASH` | Yes | no default | Scrypt password hash; plaintext passwords are never configured |
| `SESSION_SECRET_KEY` | Yes | development-only value | Random session-signing secret of at least 32 characters |
| `SESSION_MAX_AGE_SECONDS` | No | `28800` | Administrator session lifetime |

Never commit `.env`. Copy `.env.example` and supply deployment values through
the hosting platform's secret or environment-variable manager.

For PostgreSQL, either form is accepted:

```env
DATABASE_URL=postgresql://user:password@host:5432/database
DATABASE_URL=postgresql+psycopg://user:password@host:5432/database
```

Unqualified PostgreSQL URLs are normalized to the Psycopg 3 driver.

Generate the administrator password hash interactively and put its output in
`ADMIN_PASSWORD_HASH`:

```bash
python -m scripts.generate_admin_password_hash
```

## Database migrations

Apply all migrations before starting a new application release:

```bash
alembic upgrade head
```

Inspect the current revision:

```bash
alembic current
```

Check whether ORM metadata differs from the migration head:

```bash
alembic check
```

Do not use `Base.metadata.create_all()` in deployed environments. Alembic owns
the schema lifecycle.

## Running locally

Start the development server:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Set `ADMIN_PASSWORD_HASH`, open `http://127.0.0.1:8000/login`, create an
application, and use its
table actions to copy the Smart Link or download the QR image.

The generated image contains only the Smart Link redirect URL. It is returned
from memory and is never saved by the service.

## HTTP endpoints

| Method | Endpoint | Result |
| --- | --- | --- |
| `GET` | `/` | Redirect to the internal dashboard |
| `GET`, `POST` | `/login` | Administrator sign-in |
| `POST` | `/logout` | End the administrator session |
| `GET` | `/dashboard` | Application and Smart Link inventory overview |
| `GET` | `/applications` | List and search managed applications |
| `GET` | `/applications/{id}` | Application statistics and 20 latest scans |
| `POST` | `/applications` | Create an application and automatic slug |
| `POST` | `/applications/{id}/edit` | Update application name and store URLs |
| `POST` | `/applications/{id}/delete` | Permanently delete an application |
| `GET` | `/analytics` | Aggregated scan analytics and simple charts |
| `GET`, `POST` | `/settings` | View and persist company and QR defaults |
| `GET` | `/about` | Runtime and deployment information |
| `GET` | `/l/{slug}` | SEO-friendly public application landing page |
| `GET` | `/links/{slug}/qr` | Generate a PNG QR; `download=true` returns an attachment |
| `GET` | `/d/{slug}` | Device-aware HTTP 302 redirect with failure-isolated scan recording |
| `GET` | `/health` | Database-backed deployment health check |

Inactive redirects, landing pages, and QR requests return `410 Gone`. Desktop
redirect requests open `/l/{slug}` for manual store selection. Unknown slugs
return `404 Not Found`.

## API documentation

With the service running locally:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

## Deployment on Render

The repository includes a production-oriented [`render.yaml`](render.yaml)
Blueprint with:

- a Starter Python web service;
- a private Basic PostgreSQL database;
- dependency installation during build;
- `alembic upgrade head` as the pre-deploy command;
- Uvicorn bound to `0.0.0.0:$PORT`;
- database-backed health checks against `/health`;
- deployment only after GitHub checks pass.

To deploy:

1. Push `main` to GitHub.
2. In Render, create a new Blueprint and select this repository.
3. Generate an administrator password hash locally and provide it as
   `ADMIN_PASSWORD_HASH`; Render generates the session secret.
4. Provide `PUBLIC_BASE_URL` when prompted. Use the final custom domain or
   Render public URL with HTTPS.
5. Update `COMPANY_NAME` and optionally add `COMPANY_LOGO_URL`.
6. Confirm the migration and `/health` check succeed before routing traffic.

The Blueprint blocks public database ingress. Application-to-database traffic
uses Render's private connection string.

## Project structure

```text
.
├── .github/                  # CI, issue forms, and PR template
├── alembic/                  # Migration runtime and revisions
├── app/
│   ├── models/               # SQLAlchemy models
│   ├── routers/              # HTTP transport layer
│   ├── services/             # Application and generator logic
│   ├── static/               # Management UI and public-page assets
│   ├── templates/            # Management and public HTML templates
│   ├── config.py             # Immutable environment configuration
│   ├── database.py           # Engine and session dependency
│   └── main.py               # FastAPI application composition
├── .env.example              # Safe local configuration template
├── alembic.ini               # Alembic configuration
├── render.yaml               # Render infrastructure Blueprint
├── requirements.txt          # Pinned runtime dependencies
└── requirements-dev.txt      # Development-only quality tooling
```

## Git workflow

The project uses two long-lived branches only:

- `main`: reviewed, production-ready releases
- `dev`: integration branch for active development

Open ordinary pull requests against `dev`. Release pull requests merge `dev`
into `main` after CI passes. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Security and support

Report vulnerabilities privately according to [SECURITY.md](SECURITY.md). For
usage questions and general help, see [SUPPORT.md](SUPPORT.md).

Admin pages and state-changing forms require an authenticated session and a
session-bound CSRF token. Production cookies are HTTP-only, Secure, and
SameSite=Lax. Smart Link, landing, and QR routes remain public by design.

## Contributing

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) and
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) before opening an issue or pull
request.

## License

This project is available under the [MIT License](LICENSE).
