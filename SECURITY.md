# Security Policy

## Supported versions

Security fixes are applied to the latest code on `main` and to the most recent
published release. Older, unreleased snapshots are not supported.

| Version | Supported |
| --- | --- |
| Latest release | Yes |
| `main` | Yes |
| Older releases | No |

## Reporting a vulnerability

Do not disclose suspected vulnerabilities in public issues, discussions, pull
requests, or social media.

Use GitHub's private vulnerability reporting feature:

1. Open this repository's **Security** tab.
2. Select **Advisories**.
3. Select **Report a vulnerability**.

Include the affected endpoint or component, reproduction steps, impact,
environment details, and any suggested mitigation. Remove real credentials,
personal data, and production database contents from the report.

Maintainers will acknowledge a complete report as soon as practical, assess
severity, coordinate a fix, and publish disclosure details after users have a
reasonable opportunity to update. Please allow the maintainers to complete
that process before public disclosure.

## Security expectations

- Never commit `.env`, credentials, tokens, private keys, or production data.
- Use PostgreSQL and HTTPS in production.
- Keep `APP_DEBUG=false` in deployed environments.
- Restrict database ingress and use the hosting provider's private network.
- Apply Alembic migrations and dependency updates through reviewed changes.
