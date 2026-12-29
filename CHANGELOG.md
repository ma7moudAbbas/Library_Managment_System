# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-29

Initial preview release: Odoo 20 port + Docker deployment.

### Added

- Odoo 20 Community port of the `my_library` addon (`20.0.1.0.0`), including
  `library.book`, `library.book.category`, `library.member`, and `base.archive` models.
- Book lifecycle workflow (`draft`, `available`, `borrowed`, `lost`) with guarded
  state transitions and form buttons.
- Odoo 20 APIs throughout: `<list>` views, `_compute_display_name`,
  `_search_display_name`, `models.Constraint`, `_read_group`, `@api.model_create_multi`,
  `env.user.has_group`, and unified `ir.access` CSV.
- Security group `Librarians` with unified access rules and protected `manager_remarks`.
- Demo data: 10 books, 5 categories, and 4 authors, loaded with `--with-demo`.
- Docker setup: `Dockerfile` (baked addon, `odoo:20.0`), `docker-compose.yml`
  (Odoo 20 + PostgreSQL 16, healthcheck, named volumes, host port 8020, auto-install
  with demo data), `docker/odoo.conf`, and `.env.example`.
- Odoo `TransactionCase` tests for models, constraints, workflow, security, and categories.
- GitHub Actions CI workflow: Compose validation, Docker build/smoke test, module tests.
- README with screenshots, quick start, Odoo 20 migration notes, and roadmap.
- LGPL-3 license file.

### Known limitations

- `library.loan` (loan circulation, due dates, overdue tracking) is not implemented yet.
- No dedicated menus/views for members, no borrow/return wizard, PDF report, or OWL dashboard.
- V2 JSON API and React member portal are planned, not implemented.
- Docker setup is intended for local development/portfolio demos, not production hardening.

[0.1.0]: https://github.com/ma7moudAbbas/Library_Managment_System/releases/tag/v0.1.0
