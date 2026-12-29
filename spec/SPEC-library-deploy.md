# Spec: library-deploy — Docker setup (V1)

## Objective

Provide a one-command Docker setup for the project: an Odoo 20 image with the `my_library`
addon **baked into the image** (no bind mount), a PostgreSQL 16 service, persistent volumes,
and automatic module installation on first boot. Target audience: portfolio reviewers and
local development; production hardening is out of scope.

## Tech Stack

- Docker 29 + Docker Compose v2
- Base image `odoo:20.0` (official, verified on Docker Hub; default `ODOO_RC=/etc/odoo/odoo.conf`,
  user `odoo`, addons path `/mnt/extra-addons`, data dir `/var/lib/odoo`)
- Database `postgres:16` (Odoo 20 requires PostgreSQL >= 16)
- No extra Python/JS build step

## Commands

Run from the addon repo root (`~/workspace/Odoo_20/custom_addons/my_library`):

```bash
cp .env.example .env                 # edit POSTGRES_PASSWORD if desired
docker compose config                # validate compose + env interpolation
docker compose up -d --build         # build image, start db + odoo, auto-install my_library
docker compose logs -f odoo          # watch install logs
# open http://localhost:8020  (admin / admin)

docker compose restart odoo          # idempotent: module is already installed, no reinstall
docker compose down                  # stop, keep volumes/data
docker compose down -v               # stop and wipe db + filestore (fresh reset)

# run module tests inside the image against a throwaway DB (after port)
docker compose run --rm odoo odoo server -c /etc/odoo/odoo.conf \
  -d test_library -i my_library --test-tags /my_library --stop-after-init
```

## Project Structure

```
Dockerfile             # FROM odoo:20.0; copy odoo.conf + addon into /mnt/extra-addons/my_library
docker/odoo.conf       # [options]: addons_path, data_dir, http_interface, list_db, etc.
docker-compose.yml     # services: odoo (build .), db (postgres:16), named volumes, healthcheck
.env.example           # POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB, ODOO_DB_NAME, ODOO_PORT
.dockerignore          # .git, __pycache__, *.pyc, spec/, graphify-out/, .env, Dockerfile, compose
.gitignore             # add .env, __pycache__/, *.pyc (keep runtime/secret files out of git)
```

## Implementation Notes

- Dockerfile (baked addon, non-root runtime):

```dockerfile
FROM odoo:20.0

USER root
COPY docker/odoo.conf /etc/odoo/odoo.conf
COPY --chown=odoo:odoo . /mnt/extra-addons/my_library
RUN chown odoo:odoo /etc/odoo/odoo.conf
USER odoo
```

- Compose details:
  - `odoo` build context `.`; command `odoo server -c /etc/odoo/odoo.conf --with-demo -d ${ODOO_DB_NAME:-library} -i my_library`
    (`-i` only installs when the module state is `uninstalled`, verified in Odoo 20
    `modules/loading.py`, so restarts are idempotent; `--with-demo` is needed because Odoo 20
    defaults to no demo data, and it only applies when the module/DB is first initialized).
    Because the image entrypoint expects the first arg `odoo` and prepends DB args, this
    command shape works with the official entrypoint.
  - DB connection via official image env vars: `HOST=db`, `POSTGRES_USER`,
    `POSTGRES_PASSWORD` (entrypoint appends `--db_host/--db_user/--db_password` when not
    present in `odoo.conf`; no credentials baked into `odoo.conf` or Dockerfile).
  - `db`: `postgres:16`, `POSTGRES_DB=postgres` (maintenance db; Odoo creates `${ODOO_DB_NAME}`),
    named volume `pg_data:/var/lib/postgresql/data`, healthcheck
    `pg_isready -U ${POSTGRES_USER} -d postgres`; `odoo` `depends_on: db: condition: service_healthy`.
  - `odoo`: named volume `odoo_data:/var/lib/odoo` (filestore/sessions); `restart: unless-stopped`;
    port publishing `${ODOO_PORT:-8020}:8069` (host 8069 is already in use on this machine;
    8020 is configurable in `.env`).
  - `docker/odoo.conf`: `addons_path = /mnt/extra-addons`, `data_dir = /var/lib/odoo`,
    `http_interface = 0.0.0.0`, `list_db = True`, `log_level = info`, no `db_*` credentials.
  - `.dockerignore` keeps `.git`, `__pycache__`, `spec/`, `graphify-out/`, `.env`, compose and
    Docker files out of the build context.
  - `.env.example` ships with non-secret placeholder password; `.env` is gitignored.

## Testing Strategy

- `docker compose config` succeeds with `.env`.
- `docker compose build` succeeds; image contains `/mnt/extra-addons/my_library/__manifest__.py`
  and the addon is not bind-mounted (`docker compose config` shows no host mount of the addon).
- Fresh boot: `docker compose up -d` → logs show `my_library` installed with demo data
  (`data/demo.xml`), no `ERROR`/traceback; `http://localhost:8020/web/login` loads and admin can
  open the Books menu.
- Persistence: after `docker compose down && docker compose up -d`, data/DB still exist and
  module is not reinstalled; `docker compose down -v` resets to clean state.
- After `library-core` port: module tests run in the container against `test_library` and pass.

## Boundaries

- Always: keep `.env` gitignored; pin image tags (`odoo:20.0`, `postgres:16`); use healthcheck +
  `depends_on`; validate with `docker compose config`; verify `docker compose up -d --build` on
  a fresh volume before claiming done.
- Ask first: adding services (nginx, pgadmin, mailhog), changing base image tags, publishing
  extra ports, adding bind mounts, or changing the default host port.
- Never: commit `.env` or real passwords; bake credentials into the image or `odoo.conf`;
  commit Odoo core source; bind-mount the addon (baked-image requirement); run the final
  container as root; edit the old Odoo 17 project.

## Success Criteria

- `cp .env.example .env && docker compose up -d --build` on a clean checkout starts both
  services and installs `my_library` automatically on a fresh DB; no errors in `odoo` logs.
- Odoo UI reachable on `http://localhost:${ODOO_PORT}` with demo books visible.
- `my_library` files live inside the image at `/mnt/extra-addons/my_library` (not host-mounted).
- Named volumes preserve DB + filestore across restarts; `down -v` resets cleanly.
- No secrets committed; `.env` absent from git and from the image build context.
- `docker compose config` passes; `db` healthcheck reaches healthy and `odoo` waits for it.

## Out of Scope (Deferred)

- Production deployment (reverse proxy/HTTPS, workers tuning, backup/restore scripts, log
  rotation, resource limits), CI/CD, image registry publishing, Odoo.sh, Kubernetes.
- Containerizing the V2 React portal (`library-portal`).
- Demo data is enabled explicitly with `--with-demo` (Odoo 20 default is no demo); a no-demo
  toggle for production-like runs can be added later if needed.

## Resolved Defaults

- Host port 8020 (8069 is already listening on this machine).
- Admin master password left unset for local dev.
- `.env.example` uses local default `POSTGRES_PASSWORD=odoo` so
  `cp .env.example .env && docker compose up -d --build` works without edits.
- Compose enables demo data with `--with-demo` so a fresh portfolio instance shows books.
