# Smart Link

Smart Link is a small FastAPI service for publishing permanent, SEO-friendly
mobile application links. Each public landing page presents Android and iOS
download choices, recommends the visitor's platform without redirecting
automatically, and exposes search-engine and social-sharing metadata. The
homepage creates an automatic device redirect and QR from only the two store
URLs.

## Features

- Public landing pages at `/l/{slug}`
- Two-field QR creator at `/`
- Android and iOS download recommendations with both choices always visible
- Dynamic title, canonical URL, meta description, Open Graph, Twitter Card,
  and Schema.org `SoftwareApplication` metadata
- In-memory, high-error-correction PNG QR generation
- Device-aware internal redirect endpoint retained at `/d/{slug}`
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
| `APP_NAME` | No | `Smart Link` | FastAPI application name |
| `APP_VERSION` | No | `0.1.0` | Published API version |
| `APP_DEBUG` | No | `false` | Enables framework debug responses |
| `DATABASE_URL` | Yes | `sqlite:///smartqr.db` | SQLAlchemy database URL |
| `PUBLIC_BASE_URL` | Yes | `https://company.com` | Canonical origin and QR destination origin |
| `COMPANY_NAME` | Yes | `Company` | Publisher name shown in metadata and UI |
| `COMPANY_LOGO_URL` | No | empty | Absolute public logo URL; a bundled fallback is used when empty |

Never commit `.env`. Copy `.env.example` and supply deployment values through
the hosting platform's secret or environment-variable manager.

For PostgreSQL, either form is accepted:

```env
DATABASE_URL=postgresql://user:password@host:5432/database
DATABASE_URL=postgresql+psycopg://user:password@host:5432/database
```

Unqualified PostgreSQL URLs are normalized to the Psycopg 3 driver.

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

Create a local Smart Link through the database layer:

```bash
python - <<'PY'
from app.database import SessionLocal
from app.models import SmartLink

with SessionLocal.begin() as session:
    session.add(
        SmartLink(
            slug="crm",
            name="CRM",
            description=(
                "Download the official CRM mobile application for "
                "Android and iPhone."
            ),
            app_icon_url="https://company.com/assets/crm-icon.png",
            android_url=(
                "https://play.google.com/store/apps/"
                "details?id=com.company.crm"
            ),
            ios_url="https://apps.apple.com/app/id123456789",
        )
    )
PY
```

Open `http://127.0.0.1:8000/l/crm` or generate its QR code:

```bash
curl --fail --output crm.png http://127.0.0.1:8000/links/crm/qr
```

The generated image contains only the Smart Link redirect URL. It is returned
from memory and is never saved by the service.

## HTTP endpoints

| Method | Endpoint | Result |
| --- | --- | --- |
| `GET`, `POST` | `/` | Two-field Smart Link and QR creator |
| `GET` | `/l/{slug}` | SEO-friendly public application landing page |
| `GET` | `/links/{slug}/qr` | Dynamically generated `image/png` QR code |
| `GET` | `/d/{slug}` | Internal device-aware HTTP 302 store redirect |

Inactive landing pages and QR requests return `410 Gone`. Unknown slugs return
`404 Not Found`.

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
- health checks against `/docs`;
- deployment only after GitHub checks pass.

To deploy:

1. Push `main` to GitHub.
2. In Render, create a new Blueprint and select this repository.
3. Provide `PUBLIC_BASE_URL` when prompted. Use the final custom domain or
   Render public URL with HTTPS.
4. Update `COMPANY_NAME` and optionally add `COMPANY_LOGO_URL`.
5. Confirm the migration succeeds before routing production traffic.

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
│   ├── static/               # Landing-page CSS and fallback assets
│   ├── templates/            # Autoescaped HTML templates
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

## Future roadmap

Roadmap items are proposals, not committed features. Priorities should be
discussed in GitHub issues before implementation:

- automated unit and HTTP integration test coverage;
- structured application logging and production observability;
- accessibility and metadata validation in CI;
- dependency and container vulnerability scanning;
- documented backup, restore, and disaster-recovery exercises.

## Security and support

Report vulnerabilities privately according to [SECURITY.md](SECURITY.md). For
usage questions and general help, see [SUPPORT.md](SUPPORT.md).

## Contributing

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) and
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) before opening an issue or pull
request.

## License

This project is available under the [MIT License](LICENSE).
