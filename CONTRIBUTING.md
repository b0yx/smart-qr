# Contributing to Smart Link

Thank you for improving Smart Link. Contributions should remain focused,
reviewable, and compatible with the project's deliberately small architecture.

## Before contributing

- Read the [Code of Conduct](CODE_OF_CONDUCT.md).
- Search existing issues and pull requests before opening a duplicate.
- Use a GitHub issue to discuss significant behavior or architecture changes.
- Report security vulnerabilities privately according to
  [SECURITY.md](SECURITY.md), not in a public issue.

## Development setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
```

Run the service with:

```bash
uvicorn app.main:app --reload
```

## Branch workflow

Only two branches are long-lived:

- `main` contains production-ready releases.
- `dev` is the active integration branch.

Open normal pull requests against `dev`. Maintainers promote tested changes to
`main` through a release pull request. Contributor topic branches may exist in
forks, but this repository does not retain additional long-lived branches.

## Commit messages

Use Conventional Commits with a specific imperative summary:

```text
feat: add a supported capability
fix: correct device detection
docs: clarify Render deployment
chore: update repository tooling
refactor: simplify code without changing behavior
```

Avoid vague messages such as `update`, `changes`, or `fix stuff`.

## Pull requests

A pull request should:

- solve one coherent problem;
- preserve router → service → database boundaries;
- include an Alembic revision for every schema change;
- avoid generated images, local databases, secrets, and cache files;
- update documentation when configuration or operations change;
- pass all repository checks;
- explain deployment or migration impact.

Before submitting:

```bash
python -m compileall -q app alembic
ruff check .
ruff format --check .
alembic upgrade head
alembic check
python -m pip check
```

Use a temporary database when validating migrations so local data is not
overwritten.

## Style

- Target Python 3.12 or newer.
- Add type hints to new Python code.
- Use SQLAlchemy 2.0 typed ORM APIs and Pydantic v2.
- Keep business logic out of routers.
- Prefer focused docstrings that explain intent rather than restating code.
- Keep credentials and deployment-specific values in environment variables.

## Review

Maintainers may request changes for correctness, scope, security,
maintainability, migration safety, or operational readiness. Approval does not
guarantee immediate release.
