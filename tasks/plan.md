# Implementation Plan: Odoo 20 port + Docker setup

Source specs: `spec/SPEC-library-core.md` (port tasks only), `spec/SPEC-library-deploy.md`

## Overview

Make `my_library` installable on Odoo 20 (currently Odoo 17 code), cover the ported
behavior with Odoo tests, and Dockerize the addon with a baked image + PostgreSQL 16
compose stack that auto-installs the module on first boot. The `library.loan` domain model
from `SPEC-library-core.md` is deferred to the next plan cycle; this cycle delivers the
working Odoo 20 port + Docker run.

Defaults chosen for unanswered spec questions:
- Deployment: Dockerfile + compose + auto-install, baked addon, `odoo:20.0` + `postgres:16`.
- Host port 8020 (8069 is occupied on this machine).
- `.env.example` uses local default password `odoo` so `cp .env.example .env && docker compose up` works unmodified.
- Page constraint relaxed to `CHECK (pages >= 0)` (default 0 would violate `> 0`).

## Architecture Decisions

- Fresh install on Odoo 20 (no Odoo 17 DB migration); module version `20.0.1.0.0`.
- Use only Odoo 20 APIs: `models.Constraint`, `@api.model_create_multi`,
  `_compute_display_name`, `_search_display_name`, `env.user.has_group`, `_read_group`,
  `<list>` views, `res.groups.user_ids`, remove `_check_recursion`.
- Odoo 20 CLI uses `odoo server`; official `odoo:20.0` entrypoint resolves
  `POSTGRES_USER`/`POSTGRES_PASSWORD` and waits for Postgres.
- `-i my_library` in the compose command is idempotent (installs only when state is
  `uninstalled`), so restarts don't reinstall.
- Runtime command `my_library` is baked at `/mnt/extra-addons/my_library`; no bind mount.

## Task List

### Phase 1: Odoo 20 port
- [x] Task 1: Port manifest, models, security and views to Odoo 20 APIs
- [x] Task 2: Add Odoo `TransactionCase` tests for ported behavior + bug reproductions for borrowed state
- [x] Task 3: Install on fresh Odoo 20 DB (with demo) and run test suite clean

### Checkpoint: Port
- [x] Fresh install with demo succeeds, no errors/warnings from module
- [x] `--test-tags /my_library` passes

### Phase 2: Docker
- [x] Task 4: Add Dockerfile, compose, odoo.conf, .env.example, .dockerignore, .gitignore
- [x] Task 5: Build + run compose on fresh volumes; verify module auto-installed with demo data
- [x] Task 6: Verify restart idempotency, volume persistence, `down -v` reset, tests in container

### Checkpoint: Complete
- [x] `docker compose up -d --build` works from clean state
- [x] UI reachable on 8020, books visible
- [x] No secrets/untracked junk committed; increments committed

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Odoo 20 has more breaking changes than spec listed | Med | Install/run on fresh DB early, fix as surfaced |
| `odoo:20.0` image pull slow/offline | Med | Verified manifest exists; pull during build with long timeout |
| Demo XML/data invalid on Odoo 20 | Med | Install with demo enabled and inspect logs |
| Tests using removed APIs (`assertRaises` etc.) | Low | Use Odoo 20 `TransactionCase`, verify with actual run |

## Open Questions

- Loan workflow + loan defaults (deferred to next cycle's `library.loan` task).
- `ODOO_ADMIN_PASSWD` not set (localhost dev only).

---

# Phase 3: Publish to GitHub (`v0.1.0` preview)

Goal: make the repository presentable and self-verifying so it can be published now, with
V1 feature work continuing afterwards on short-lived branches.

## Tasks

1. Repo hygiene: fix `.gitignore` (`.env`, `__pycache__`, `graphify-out/`), trim
   `.dockerignore`, confirm no secrets or generated artifacts are tracked.
2. Docs: full `README.md` (overview, screenshots, features, quick start, tests, Odoo 20 port
   notes, roadmap), `CHANGELOG.md`, and LGPL-3 `LICENSE` matching the manifest.
3. Screenshots: capture books list, book form, and categories list from the running demo
   stack into `docs/screenshots/`.
4. CI: `.github/workflows/ci.yml` — compose config check, build + start stack, wait for
   `/web/login` HTTP 200, run module tests in container, tear down volumes.
5. Publish: switch `origin` to SSH, push `main`, tag `v0.1.0`, confirm CI run is green, and
   verify fresh-clone bootstrap (`cp .env.example .env && docker compose up -d --build`).

## Checkpoint: Published

- [x] Repo has README, LICENSE, CHANGELOG, screenshots, CI workflow
- [x] No secrets/generated junk tracked
- [x] `main` pushed to GitHub and `v0.1.0` tag pushed
- [x] GitHub Actions CI run is green
- [x] Fresh clone + Docker quickstart verified locally

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| CI differs from local Docker flow | Med | Use the same compose commands locally in a clean isolated project before pushing |
| Screenshots contain dev-only state | Low | Capture from demo DB with admin user; no personal data |
| Accidental secret commit (`.env`) | High | `.gitignore` excludes `.env`; verify `git ls-files` before push |
