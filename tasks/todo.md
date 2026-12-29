# Todo: Odoo 20 port + Docker

## Task 1: Port manifest, models, security and views to Odoo 20 APIs

**Description:** Bump manifest to `20.0.1.0.0`, migrate Python APIs (`_compute_display_name`,
`_search_display_name`, `models.Constraint`, `@api.model_create_multi`, `env.user.has_group`,
`_read_group`, `ValidationError` import, remove `_check_recursion`, add missing `borrowed`
state), update `res.groups` XML to `user_ids`, convert views to `<list>` and `list,form`.

**Acceptance criteria:**
- [x] No Odoo 17-only APIs remain (`name_get`, `_name_search`, `<tree>`, `user_has_groups`, `_sql_constraints`, `_check_recursion`, `read_group(`, `name="users"` on `res.groups`)
- [x] Manifest version `20.0.1.0.0`, license set
- [x] `borrowed` state selectable and transitions work

**Verification:**
- [x] Fresh Odoo 20 DB install (`-i my_library`) succeeds with demo data
- [x] grep check over addon passes

**Dependencies:** None

**Files likely touched:**
- `__manifest__.py`
- `models/library_book.py`
- `models/library_book_categ.py`
- `security/groups.xml`
- `views/library_book.xml`
- `views/library_book_categ.xml`

**Estimated scope:** M (6 files)

---

## Task 2: Add Odoo tests for ported behavior

**Description:** Add `tests/` package with `TransactionCase` tests for display name/search,
SQL + Python constraints, state transitions (including borrowed), `manager_remarks` protection,
category hierarchy/recursion, `books_by_category`.

**Acceptance criteria:**
- [x] Tests cover each migrated behavior and the borrowed-state bug
- [x] Tests are part of the addon (`tests/__init__.py` imports test modules)

**Verification:**
- [x] `--test-tags /my_library` runs and passes on a fresh DB
- [x] Failing-before-fix proof for borrowed state captured in dev loop

**Dependencies:** Task 1

**Files likely touched:**
- `tests/__init__.py`
- `tests/test_library_book.py`
- `tests/test_library_book_categ.py`

**Estimated scope:** M (3 files)

---

## Task 3: Fresh install + test run on Odoo 20

**Description:** Run Odoo 20 locally with `venv_20` against fresh DBs (with demo + test DB),
fix anything surfaced by module install/demo data/tests.

**Acceptance criteria:**
- [x] Install log has no ERROR/traceback from `my_library`
- [x] Demo data loads (books/categories/partners)
- [x] All module tests pass

**Verification:**
- [x] `odoo-bin server ... -d library20_dev -i my_library --stop-after-init` exit 0
- [x] `odoo-bin server ... -d library20_test -i my_library --test-tags /my_library --stop-after-init` exit 0

**Dependencies:** Tasks 1-2

**Files likely touched:** fixes in module files as needed

**Estimated scope:** S

---

## Checkpoint: Port
- [x] Fresh install with demo passes clean
- [x] Module tests pass

---

## Task 4: Add Docker files

**Description:** Create `Dockerfile`, `docker-compose.yml`, `docker/odoo.conf`, `.env.example`,
`.dockerignore`, `.gitignore` per `spec/SPEC-library-deploy.md`.

**Acceptance criteria:**
- [x] Image bakes addon into `/mnt/extra-addons/my_library` and runs as `odoo`
- [x] Compose has `odoo` + `db` (`postgres:16`), healthcheck, named volumes, port 8020:8069
- [x] Auto-install command `odoo server -c /etc/odoo/odoo.conf -d ... -i my_library`
- [x] Credentials come from `.env`; no secrets committed

**Verification:**
- [x] `docker compose config` passes
- [x] `docker compose build` succeeds

**Dependencies:** Task 3 (module installable)

**Files likely touched:**
- `Dockerfile`
- `docker-compose.yml`
- `docker/odoo.conf`
- `.env.example`
- `.dockerignore`
- `.gitignore`

**Estimated scope:** M (6 files)

---

## Task 5: Run via Docker and verify

**Description:** `cp .env.example .env && docker compose up -d --build`, wait for install,
verify logs, HTTP reachable, module installed with demo data in DB.

**Acceptance criteria:**
- [x] Both services up, db healthy, odoo serving on 8020
- [x] `my_library` state installed; demo books present
- [x] No ERROR/traceback in odoo logs

**Verification:**
- [x] HTTP request to `/web/login` returns 200
- [x] psql query shows module installed and demo books count > 0

**Dependencies:** Task 4

**Files likely touched:** Docker/config fixes if needed

**Estimated scope:** S

---

## Task 6: Persistence, restart and tests in container

**Description:** Verify idempotent restart, volume persistence across `down`/`up`,
`down -v` clean reset, and run module tests in container against throwaway DB.

**Acceptance criteria:**
- [x] Restart does not reinstall/reinitialize; data remains
- [x] `down -v` + up yields clean DB with module installed
- [x] Container test run passes

**Verification:**
- [x] `docker compose restart odoo` logs clean
- [x] `docker compose down && docker compose up -d` retains books
- [x] `docker compose run --rm odoo odoo server ... --test-tags /my_library ...` passes

**Dependencies:** Task 5

**Files likely touched:** any config adjustments

**Estimated scope:** S

---

## Checkpoint: Complete
- [x] Docker run + Odoo 20 port verified end-to-end
- [x] Commits made per increment

---

# Phase 3: Publish to GitHub (`v0.1.0` preview)

## Task 7: Repo hygiene + docs

**Description:** Fix `.gitignore`/`.dockerignore`, add full `README.md`, `CHANGELOG.md`,
LGPL-3 `LICENSE`, and README screenshots.

**Acceptance criteria:**
- [x] `graphify-out/` ignored; `.env` remains ignored and untracked
- [x] README covers overview, screenshots, features, quick start, tests, architecture, Odoo 20 notes, roadmap
- [x] `LICENSE` is LGPL-3; `CHANGELOG.md` lists `0.1.0`

**Verification:**
- [x] `git check-ignore graphify-out/ .env` passes
- [x] `git ls-files` contains no `.env` or generated report files

**Estimated scope:** S

---

## Task 8: GitHub Actions CI

**Description:** Add `.github/workflows/ci.yml` that validates compose config, builds/starts
the stack, waits for `/web/login` HTTP 200, runs module tests in a throwaway DB, and tears
down.

**Acceptance criteria:**
- [x] Workflow triggers on push/PR to `main` and manual dispatch
- [x] Workflow runs the same commands verified locally

**Verification:**
- [x] YAML parses; local isolated run of workflow commands succeeds
- [x] GitHub Actions run on `main` is green

**Estimated scope:** S

---

## Task 9: Publish `v0.1.0`

**Description:** Point `origin` to SSH remote, commit changes, push `main`, tag `v0.1.0`,
push tag, verify fresh clone quickstart.

**Acceptance criteria:**
- [x] `main` and tag `v0.1.0` visible on GitHub
- [x] Fresh clone + `cp .env.example .env && docker compose up -d --build` works
- [x] CI green on pushed commit

**Verification:**
- [x] `git ls-remote origin` shows `main` and `refs/tags/v0.1.0`
- [x] GitHub Actions API reports conclusion `success`
- [x] Clean clone smoke test passes locally

**Estimated scope:** S

---

## Checkpoint: Published
- [x] Public repo complete, CI green, `v0.1.0` pushed
