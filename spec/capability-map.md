# Capability Map: Library Management + Member Portal (Odoo 20)

Status: Odoo 20 port + Docker deploy delivered; `library-admin` and V2 pending

Target platform: **Odoo 20 Community**. The module is a training project with demo data only,
so the upgrade from Odoo 17 is a **code port + fresh install**, not a database migration.

Job-focus (Junior Odoo Developer): V1 (job-ready) is the backend + native Odoo UI + one OWL
component. V2 (portfolio bonus) adds a JSON API and a React member portal.

Hybrid architecture:
- **Staff / back-office**: native Odoo 20 (XML views, wizards, reports, OWL widget).
- **Patron / member portal (V2)**: external SPA (React + TypeScript + Vite) consuming a versioned JSON API exposed by the addon.

| Module id | Priority | Responsibility | Depends on |
|---|---|---|---|
| `library-core` | V1 | Port to Odoo 20 (`20.0.1.0.0`): `<tree>`→`<list>`, `view_mode`, `name_get`→`_compute_display_name`, `_name_search`→`_search_display_name`, `res.groups.users`→`user_ids`, `read_group`→`_read_group`, `_sql_constraints`→`models.Constraint`, `user_has_groups`→`env.user.has_group`, remove `_check_recursion` (ORM handles parent loops), `create` with `@api.model_create_multi`, `ir.model.access`→`ir.access` unified access/rule model, explicit `_inherits` for delegated models; fix missing `borrowed` state; loan/borrow model; member account linkage; ACLs; demo data; model tests | — |
| `library-deploy` | V1 | Dockerize the project: `Dockerfile` (base `odoo:20.0`) with addon baked in, `docker-compose.yml` (web + PostgreSQL 16), `docker/odoo.conf`, `.env.example`, `.dockerignore`; auto-install module on first boot with demo data (`--with-demo`); default host port 8020 | `library-core` (for install verification) |
| `library-admin` | V1 | Odoo-native staff UI: menus, list/form/kanban/search views, borrow/return wizard, QWeb PDF report, OWL 3 stats/dashboard widget | `library-core` |
| `library-api` | V2 (bonus) | Versioned HTTP JSON API inside the addon: `/api/v1/catalog` public endpoints, `/api/v1/me/loans`, auth (session cookie + API key), pagination/filtering, error contract, CORS for dev origin, API tests and docs | `library-core` |
| `library-portal` | V2 (bonus) | React + TypeScript + Vite member SPA: public catalog search/filter, book detail, login, my loans, responsive UI, API client, frontend tests | `library-api` |

Build order: **V1** `library-core` → `library-deploy` → `library-admin` (job-ready checkpoint) → **V2** `library-api` → `library-portal`

## Assumptions

1. Target Odoo 20 Community from local source `~/workspace/Odoo_20/odoo` (`20.0.0`) and `~/workspace/Odoo_20/venv_20` (Python 3.12); minimum PostgreSQL version is 16 (verified in `odoo/release.py`).
2. Addon lives at `/home/mahmoud/workspace/Odoo_20/custom_addons/my_library` (its own git repo); specs stay in `my_library/spec/`. The old `Odoo_17` copy and `library` DB (17.0.1.3) are left untouched.
3. Odoo 20 ships OWL 3 (`3.0.0-alpha.50`), so `library-admin`'s widget must be written against OWL 3, not the cookbook's OWL 2 syntax.
4. Staff users are Odoo internal users; librarians get `my_library.group_librarian`. Portal members get Odoo portal accounts (`res.users` portal group) linked to `library.member` via `partner_id` (V2).
5. V2 API is a custom REST-style JSON controller under `/api/v1`; SPA uses the Odoo session cookie after a login endpoint, with API keys allowed for non-interactive clients; CORS limited to the Vite dev origin.
6. V2 frontend stack: React 19 + TypeScript + Vite + React Router + TanStack Query. No UI kit decided yet.
7. Docker uses official `odoo:20.0` base image (verified on Docker Hub) and `postgres:16` (Odoo 20 minimum), with addon baked into the image, credentials via `.env`, auto-install on first boot, `--with-demo` (Odoo 20 defaults to no demo data), and host port 8020 (8069 is already in use on this machine); deployment/CI/production hardening beyond local compose is deferred.

## Open Questions

- Loan workflow V1 (for `library-core`): request + librarian approval, or self-checkout with availability rules?
- Keep the React portal as V2 bonus, or cut it entirely for now?
