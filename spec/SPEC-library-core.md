# Spec: library-core — Odoo 20 viability + domain backend (V1)

## Objective

Port the existing `my_library` addon from Odoo 17 to **Odoo 20 Community**, fix its current
model-layer bugs, and complete the V1 domain backend (books, categories, members, loans) with
security and model tests.

User: library staff (Odoo internal users, with `my_library.group_librarian` for managers).
Success: module installs cleanly on a fresh Odoo 20 database and its business rules are tested.

## Tech Stack

- Odoo 20 Community (`20.0.0` local source; Python 3.12; OWL 3 for later UI work)
- PostgreSQL 16+ (Odoo 20 `MIN_PG_VERSION = 16`)
- Module version `20.0.1.0.0`, depends on `base` only

## Commands

```bash
# local venv run (Odoo 20 CLI uses the `server` subcommand)
~/workspace/Odoo_20/venv_20/bin/python ~/workspace/Odoo_20/odoo/odoo-bin server \
  --addons-path ~/workspace/Odoo_20/odoo/addons,~/workspace/Odoo_20/odoo/odoo/addons,~/workspace/Odoo_20/custom_addons \
  -d library_20 -i my_library --stop-after-init
# add --with-demo to also load demo data (Odoo 20 defaults to no demo data)

# tests (after module is installed or with -i on a fresh test db)
~/workspace/Odoo_20/venv_20/bin/python ~/workspace/Odoo_20/odoo/odoo-bin server \
  --addons-path ~/workspace/Odoo_20/odoo/addons,~/workspace/Odoo_20/odoo/odoo/addons,~/workspace/Odoo_20/custom_addons \
  -d library_20_test -i my_library --test-tags /my_library --stop-after-init
```

Docker equivalents are defined in `SPEC-library-deploy.md`.

## Project Structure

```
models/library_book.py        # LibraryBook, ResPartner, LibraryMember (migrated + fixed)
models/library_book_categ.py  # BookCategory (migrated, recursion check removed)
models/library_loan.py        # NEW: LibraryLoan (request/borrow/return workflow)
security/groups.xml           # group_librarian (Odoo 20 field names)
security/ir.access.csv        # Odoo 20 unified ACL/rule rows incl. library.loan
views/library_book.xml        # form/list/search views (Odoo 20 <list>)
views/library_book_categ.xml  # form/list views (Odoo 20 <list>)
views/library_loan.xml        # NEW: list/form/search + menus
views/library_menu.xml        # NEW: top-level menus (or keep menus in existing view files)
data/data.xml                 # keep existing company/partner data
data/library_sequence.xml     # NEW: ir.sequence for loan reference
data/demo.xml                 # existing demo data (+ sample loans after core)
tests/__init__.py
tests/test_library_book.py
tests/test_library_loan.py
tests/test_security.py
```

## Required Odoo 20 migrations (verified against local Odoo 20 source)

| Current (17) | Odoo 20 |
|---|---|
| `version: "17.0"` | `"20.0.1.0.0"` (+ `"license": "LGPL-3"`) |
| `<tree>`, `view_mode>tree,form` | `<list>`, `view_mode>list,form` (rename `*_view_tree` → `*_view_list`) |
| `name_get()` override | `_compute_display_name(self)` with `@api.depends("name", "date_release")` |
| `_name_search(...)` override | `_search_display_name(self, operator, value)` returning a domain |
| `res.groups` `<field name="users">` | `<field name="user_ids">` |
| `_sql_constraints = [...]` (unsupported in 20) | class attributes: `_name_uniq = models.Constraint("UNIQUE (name)", "...")`, `_positive_page = models.Constraint("CHECK (pages >= 0)", "...")` |
| `create(self, values)` | `@api.model_create_multi def create(self, vals_list)` (loop `vals_list`) |
| `self.user_has_groups("my_library.group_librarian")` (removed) | `self.env.user.has_group("my_library.group_librarian")` |
| `BookCategory._check_hierarchy` calling `self._check_recursion()` (removed) | delete the custom constraint; Odoo 20 `_parent_store_update` rejects loops itself (`UserError`) |
| `self.read_group(domain, fields, groupby)` | `self._read_group(domain, groupby, ["pages:sum"])` |
| `state` Selection missing `"borrowed"` (used by `change_state`) | add `("borrowed", "Borrowed")` |
| `security/ir.model.access.csv` (`id,name,model_id:id,group_id:id,perm_*`) | Odoo 20 replaces `ir.model.access` + `ir.rule` with `ir.access`; rename to `security/ir.access.csv` with `id,name,model_id,group_id/id,operation,domain` (`operation` subset of `crud`; `base.group_everyone` for global permissions; empty `group_id` + domain = restriction) |
| `library.member` `partner_id` delegate without `_inherits` | add `_inherits = {"res.partner": "partner_id"}` and make `partner_id` `required=True, ondelete="cascade"` (Odoo 20 validates delegation explicitly) |
| demo data loaded by default on install | Odoo 20 defaults to no demo data; pass `--with-demo` on fresh DB to load `data/demo.xml` |

Also verify during the port: `_referencable_models` (`ir.model.search([("field_id.name", "=", "message_ids")])`),
HTML field attrs, `_parent_store` / `parent_path`, and demo XML `<function>` calls on a fresh DB.

## Domain additions (V1)

- **`library.loan`** model: `name` (sequence `LOAN/00001`), `book_id`, `member_id`, `loan_date`
  (default today), `due_date` (default loan_date + 14 days), `return_date`, `state`
  (`requested`, `borrowed`, `returned`, `cancelled`), `is_overdue` (computed), `notes`.
  - Methods: `action_request`, `action_approve` (librarian only; checks book is `available`,
    sets book to `borrowed`), `action_return` (sets `return_date`, book back to `available`),
    `action_cancel`.
  - Constraints: `due_date >= loan_date`; no second active (`requested`/`borrowed`) loan for the
    same book; a book in `lost` state cannot be borrowed.
- **`library.book`**: `loan_ids` One2many; `active_loan_id` or `is_available` helper if needed by
  the UI; state transitions updated to keep book and loan states consistent.
- **`library.member`**: `loan_ids` One2many; `active` flag inherited? keep as-is unless needed.
- **Security**: `library.loan` permissions via `security/ir.access.csv` rows (internal user
  read, librarian CRUD; `base.group_everyone` for global read like categories); V1: internal
  users read all, librarian manages all; member-restricted visibility deferred to V2 portal.
  Fix existing ACL rows naming and ensure no duplicate XML IDs.
- Menus: Library (Books, Categories, Members, Loans).

## Code Style

```python
from odoo import api, fields, models
from odoo.fields import Domain

class LibraryBook(models.Model):
    _name = "library.book"
    _inherit = ["base.archive"]
    _description = "Library Book"

    _name_uniq = models.Constraint("UNIQUE (name)", "Book title must be unique.")
    _positive_page = models.Constraint("CHECK (pages >= 0)", "No of pages must be positive")

    state = fields.Selection(
        [
            ("draft", "Not Available"),
            ("available", "Available"),
            ("borrowed", "Borrowed"),
            ("lost", "Lost"),
        ],
        default="draft",
    )

    @api.depends("name", "date_release")
    def _compute_display_name(self):
        for book in self:
            book.display_name = (
                f"{book.name} ({book.date_release})" if book.date_release else book.name
            )

    @api.model
    def _search_display_name(self, operator, value):
        return Domain.OR([
            Domain("name", operator, value),
            Domain("author_ids.name", operator, value),
        ])

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.user.has_group("my_library.group_librarian"):
            if any("manager_remarks" in vals for vals in vals_list):
                raise UserError("You are not allowed to modify manager_remarks")
        return super().create(vals_list)
```

Conventions: Odoo 20 APIs only, no deprecated shims, f-strings, one model per file,
XML views in `<odoo>` with stable XML IDs, demo data must use existing/moved XML IDs correctly.

## Testing Strategy

- Framework: Odoo `TransactionCase` tests under `tests/`, run with `--test-tags /my_library`
  on a fresh DB (`-i my_library`).
- Cover:
  - `library.book`: unique name and page constraints, release-date constraint, `display_name`
    compute and `display_name`/author search, state transition matrix, `manager_remarks`
    write protection for non-librarians.
  - `library.book.category`: parent hierarchy works; recursion raises `UserError`/constraint.
  - `library.loan` (deferred to next plan cycle): create request, approve/borrow/return/cancel
    flow, double-loan rejection, due-date validation, overdue computation, book state sync.
  - Security: internal user vs librarian ACLs (read/write/create/unlink).
- Manual check: install on fresh DB with demo data and open menus.

## Boundaries

- Always: run module install + tests on a fresh Odoo 20 DB before claiming done; keep view
  XML valid for Odoo 20 (no `<tree>`, no `attrs`); update specs if behavior changes.
- Ask first: adding manifest dependencies beyond `base`; adding fields/models not listed here;
  changing existing XML IDs that demo/data files depend on; deleting demo records.
- Never: edit Odoo core (`~/workspace/Odoo_20/odoo`) or the venv; use Odoo 17 APIs
  (`name_get`, `_name_search`, `user_has_groups`, `_sql_constraints`, `ir.model.access`,
  `<tree>`); commit secrets; edit the old Odoo 17 copy.

## Success Criteria

- `my_library` installs on a fresh Odoo 20 database (with and without demo data) with no
  errors and no deprecation warnings from the module.
- Books and categories menus/views open; list views use `<list>`. (Members/Loans menus and
  loan workflow are deferred to the next plan cycle.)
- All ported-behavior `tests/` pass via `--test-tags /my_library`.
- `grep` over module code (`models/`, `security/`, `views/`, `data/`, `tests/`) finds none of:
  `def name_get`, `def _name_search`, `<tree`, `user_has_groups`, `_sql_constraints`,
  deprecated `read_group(` (excluding `_read_group`), `_check_recursion`, `ir.model.access`,
  `name="users"` on `res.groups`.
- `version` is `20.0.1.0.0` and Odoo 20's ORM accepts the module without warnings.

## Out of Scope (Deferred)

- OWL widget, wizards, QWeb PDF reports, kanban views (`library-admin`).
- REST API, member portal accounts, portal record rules (`library-api`, `library-portal`).
- Database migration from Odoo 17 (fresh install only).
- Translations (`i18n/`), CI pipeline, production hardening.

## Resolved Defaults / Open Questions

- Page constraint changed to `CHECK (pages >= 0)` (implemented, tested): default `0` violated
  the original `> 0` constraint.
- Port is complete; `library.loan` and member/loan menus are deferred to the next plan cycle.
- Open for next cycle: loan workflow (librarian approval proposed vs member self-checkout) and
  loan defaults (14-day due date, `LOAN/00001` sequence prefix).
