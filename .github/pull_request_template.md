## Summary

<!-- Explain the problem and the resulting behavior. -->

## Changes

- 

## Verification

<!-- List exact commands and relevant results. -->

```text
python -m compileall -q app alembic
alembic upgrade head
alembic check
python -m pip check
```

## Deployment and migration impact

<!-- State "None" or describe configuration, migration, and rollout requirements. -->

## Checklist

- [ ] The change is focused and contains no unrelated refactoring.
- [ ] Business logic remains outside routers.
- [ ] Database changes include a reversible Alembic revision.
- [ ] Documentation and `.env.example` are updated when needed.
- [ ] No secrets, local databases, logs, caches, or generated images are included.
- [ ] Existing redirect, QR, and landing-page behavior remains compatible.
