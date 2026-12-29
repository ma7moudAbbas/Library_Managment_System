# Library Management System (Odoo 20)

[![CI](https://github.com/ma7moudAbbas/Library_Managment_System/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ma7moudAbbas/Library_Managment_System/actions/workflows/ci.yml)
[![Odoo 20.0](https://img.shields.io/badge/Odoo-20.0-714B67?logo=odoo&logoColor=white)](https://www.odoo.com/)
[![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![License: LGPL-3](https://img.shields.io/badge/License-LGPL--3-blue.svg)](LICENSE)

A library management addon for **Odoo 20 Community**, packaged with Docker and covering book
catalog management, categories, members, and role-based security. Built as a Junior Odoo
Developer portfolio project with a hybrid direction: native Odoo staff UI first, with a JSON
API + React member portal planned as a V2 bonus.

> **Status:** early preview (`v0.1.0`). The Odoo 20 port, Docker setup, tests, CI, and
> documentation are complete. Loan circulation (`library.loan`) and the admin UX (wizard,
> PDF report, OWL 3 dashboard) are next — see [Roadmap](#roadmap).

## Screenshots

| Books list | Book form |
| :---: | :---: |
| ![Books list view](docs/screenshots/books-list.png) | ![Book form view](docs/screenshots/book-form.png) |

<p align="center">
  <img src="docs/screenshots/categories-list.png" alt="Book categories list" width="720">
</p>

## Features

### Implemented

- **Book catalog** — title, short name, authors (`res.partner` many2many), publisher,
  category, release date, pages, cover image, reader rating, cost/retail price with currency,
  HTML description, internal notes, and reference document.
- **Book lifecycle workflow** — guarded transitions between `draft`, `available`,
  `borrowed`, and `lost`, with state buttons and a status bar on the form view.
- **Computed & searchable fields** — `display_name` as `Title (YYYY-MM-DD)`, name search
  across title and authors, `age_days` with inverse and search, `publisher_city` related
  field, partner `count_books`, and category page aggregation via `_read_group`.
- **Categories** — hierarchical `library.book.category` tree (`parent_id`, `child_ids`,
  `parent_path`) with loop protection handled by the Odoo 20 ORM.
- **Members** — `library.member` delegated to `res.partner` through `_inherits`
  (membership dates, member number, date of birth).
- **Security** — `Librarians` group, unified `ir.access` rules for books, categories, and
  members, and `manager_remarks` write protection for non-librarians.
- **Demo data** — 10 books, 5 categories, 4 authors, and a publisher, loaded on a fresh
  Odoo 20 database with `--with-demo`.
- **Docker** — baked addon image, PostgreSQL 16, healthcheck, named volumes, automatic
  module install with demo data, configurable host port, and idempotent restarts.
- **Tests** — Odoo `TransactionCase` suite covering models, constraints, workflow, security,
  and category recursion.
- **CI** — GitHub Actions workflow builds and starts the stack, checks HTTP readiness, runs
  the module test suite in the container, and tears down cleanly.

### Planned

- `library.loan` loan circulation model with request/approval workflow, due dates, and
  overdue tracking.
- Members and loans menus, views, and access rules.
- Borrow/return wizard, QWeb PDF report, kanban view, and OWL 3 dashboard widget.
- V2 bonus: versioned JSON API and React + TypeScript member portal.

## Tech Stack

| Layer | Choice |
| --- | --- |
| Platform | Odoo 20 Community (Python 3.12, OWL 3 web client) |
| Database | PostgreSQL 16 |
| Addon | Python models, XML views, QWeb/QWeb templates, unified `ir.access` CSV |
| Deployment | Docker + Docker Compose, `odoo:20.0`, `postgres:16` |
| Testing | Odoo `TransactionCase`, GitHub Actions CI |

## Quick Start

Requirements: Docker Engine with Docker Compose v2.

```bash
git clone https://github.com/ma7moudAbbas/Library_Managment_System.git
cd Library_Managment_System

cp .env.example .env
docker compose up -d --build
```

Open **http://localhost:8020** and log in with `admin` / `admin`.

On first boot the container builds the addon image, starts PostgreSQL 16, creates the
`library` database, and installs `my_library` with demo data. Follow progress with:

```bash
docker compose logs -f odoo
```

> Demo credentials and default database password are for local development only. Change
> them in `.env` before exposing the stack to a network.

### Configuration

`.env` is created from `.env.example` and is gitignored:

| Variable | Default | Purpose |
| --- | --- | --- |
| `POSTGRES_USER` | `odoo` | PostgreSQL user |
| `POSTGRES_PASSWORD` | `odoo` | PostgreSQL password |
| `POSTGRES_DB` | `postgres` | PostgreSQL maintenance database |
| `ODOO_DB_NAME` | `library` | Odoo database created on first boot |
| `ODOO_PORT` | `8020` | Host port mapped to Odoo's `8069` |

### Common Commands

```bash
docker compose ps                 # service status
docker compose logs -f odoo       # follow Odoo logs
docker compose restart odoo       # restart (module already installed; no reinstall)
docker compose down               # stop, keep database + filestore volumes
docker compose down -v            # stop and wipe volumes (clean reset)
docker compose up -d --build      # rebuild image and start
```

### Run the Tests

```bash
docker compose run --rm -T odoo odoo server \
  -c /etc/odoo/odoo.conf \
  -d test_library \
  -i my_library \
  --test-tags /my_library \
  --stop-after-init \
  --log-level=test
```

The same command runs in CI on every push and pull request to `main`. The workflow
(`.github/workflows/ci.yml`) validates the Compose config, builds and starts the stack,
waits for `/web/login` to return HTTP 200, runs the module tests against a throwaway
`test_library` database, and removes the volumes afterwards.

> Use a fresh database name (or reset the stack with `docker compose down -v`) when rerunning
> the test command after code changes; Odoo only reloads and runs module tests when the
> module is installed/updated in that database.

## Architecture

The addon keeps the standard Odoo architecture: models in Python, security in XML/CSV,
business views in XML, and tests as Odoo `TransactionCase` classes.

```mermaid
flowchart LR
    Browser["Browser<br/>(Odoo 20 web client)"] --> Odoo["Odoo 20 server<br/>addon: my_library"]
    Odoo --> PG[("PostgreSQL 16<br/>pg_data volume")]
    Odoo --> FS[("Odoo data<br/>odoo_data volume")]
```

- The addon is **baked into the image** at `/mnt/extra-addons/my_library`; there is no bind
  mount. Rebuild the image (`docker compose up -d --build`) after code changes if you are
  not running Odoo with a source mount.
- The database stores books, categories, members, security rules, and demo data;
  `odoo_data` stores the filestore and sessions.
- `library.member` inherits `res.partner`, so members are contacts with library-specific
  fields.
- The Docker config excludes specs, tasks, docs, CI files, and generated artifacts via
  `.dockerignore`, keeping the addon image focused.

### Project Structure

```text
my_library/
├── .github/workflows/ci.yml   # CI: compose smoke test + module tests
├── data/
│   ├── data.xml               # base data (publisher, company)
│   └── demo.xml               # demo categories, authors, books
├── docker/odoo.conf           # Odoo server config used inside the container
├── docs/screenshots/          # README screenshots
├── models/
│   ├── library_book.py        # book, archive mixin, partner extension, member
│   └── library_book_categ.py  # hierarchical book categories
├── security/
│   ├── groups.xml             # Librarians group
│   └── ir.access.csv          # Odoo 20 unified access rules
├── spec/                      # capability map + feature specs
├── tasks/                     # implementation plans and task logs
├── tests/                     # Odoo TransactionCase tests
├── views/                     # list/form/search views + menus
├── controllers/               # placeholder for the V2 JSON API
├── Dockerfile                 # baked addon image (odoo:20.0)
├── docker-compose.yml         # Odoo + PostgreSQL 16 stack
├── .env.example               # environment template
├── CHANGELOG.md
└── README.md
```

## Odoo 20 Port Notes

This project started as an Odoo 17 training addon and was ported to Odoo 20 with a fresh
install (no database migration). Notable Odoo 20 changes handled:

| Odoo 17 pattern | Odoo 20 implementation |
| --- | --- |
| `<tree>` views | `<list>` views and `view_mode` `list,form` |
| `name_get` / `_name_search` | `_compute_display_name` / `_search_display_name` |
| `_sql_constraints` | `models.Constraint` class attributes |
| `res.groups` `users` field | `user_ids` |
| `read_group` | `_read_group` |
| `user_has_groups` | `env.user.has_group` |
| `ir.model.access` + `ir.rule` | unified `ir.access` CSV (`id,name,model_id,group_id/id,operation,domain`) |
| `create` single dict | `@api.model_create_multi` |
| Implicit delegation defaults | explicit `_inherits` and required delegated `partner_id` |
| `_check_recursion` manual check | parent loop detection handled by the Odoo 20 ORM |
| Demo data on by default | `--with-demo` passed explicitly in Compose |

## Roadmap

| Version | Scope | Status |
| --- | --- | --- |
| `v0.1.0` | Odoo 20 port, models/security/views, tests, Docker, CI, docs | Released |
| `v0.2.0` | `library.loan` circulation (request/approval, 14-day due date, `LOAN/00001` sequence, overdue computation), members/loans menus + views, ACLs, tests | Planned |
| `v0.3.0` | Admin UX: kanban view, search filters/group-by, borrow/return wizard, QWeb PDF report, OWL 3 dashboard widget | Planned |
| `v0.4.0` | V2 bonus: versioned `/api/v1` JSON endpoints, API tests/docs, React + TypeScript + Vite member portal | Planned |

Detailed specs live in [`spec/`](spec/) and implementation plans/tasks in [`tasks/`](tasks/).

## License

This project is licensed under the **GNU Lesser General Public License v3.0 (LGPL-3)** —
see [LICENSE](LICENSE). The license matches the addon manifest.

## Author

**Mahmoud Abbas Mohamed** — Junior Odoo Developer portfolio project.

- GitHub: [@ma7moudAbbas](https://github.com/ma7moudAbbas)
- Website: [ma7moudAbbas.com](http://www.ma7moudAbbas.com)
