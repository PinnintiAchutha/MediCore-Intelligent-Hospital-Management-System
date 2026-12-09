# Contributing to MediCore

## Branching & Pull Request Workflow
- Branch from `main` using conventional prefixes (`feat/<scope>`, `fix/<scope>`, `test/<scope>`, `docs/<scope>`, `security/<scope>`).
- Use Conventional Commits (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `security:`, `perf:`, `build:`, `ci:`).
- Ensure `ruff check`, `pytest`, and `npm run build && npm test -- --run` pass before opening a PR.
- Include implementation summary, files changed, tests performed, review checklist, and known limitations in every PR description (see `docs/prs/`).

## Engineering Standards
- Never commit `.env` secrets, SQLite databases, or `node_modules/`.
- All new tenant-aware models must inherit `HospitalScopedModel` and views must apply `HospitalTenantQuerysetMixin`.
- Sensitive PII/financial columns must use `common.encryption.encrypt_value` / `mask_sensitive`.
- AI features must remain strictly local (no paid API keys) and include clinical decision-support guardrails.
