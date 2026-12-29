from datetime import timedelta
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class BaseArchive(models.AbstractModel):
    _name = "base.archive"
    _description = "Archive Mixin"
    # Enable archive/unarchive
    active = fields.Boolean(default=True)

    def do_archive(self):
        for record in self:
            record.active = not record.active


class LibraryBook(models.Model):
    _name = "library.book"
    _inherit = ["base.archive"]
    _description = "Library Book"
    _order = "date_release desc, name"
    _rec_name = "short_name"
    name = fields.Char("Title", required=True)
    short_name = fields.Char("Short Title", required=True)
    notes = fields.Text("Internal Notes")
    state = fields.Selection(
        [
            ("draft", "Not Available"),
            ("available", "Available"),
            ("borrowed", "Borrowed"),
            ("lost", "Lost"),
        ],
        "State",
        default="draft",
    )
    description = fields.Html("Description", sanitize=True, strip_style=False)
    cover = fields.Binary("Book Cover")
    out_of_print = fields.Boolean("Out of Print?")
    date_release = fields.Date("Release Date")
    date_updated = fields.Datetime("Last Updated")
    pages = fields.Integer(
        "Number of Pages",
        groups="base.group_user",
        help="Total book page count",
        company_dependent=False,
    )
    reader_rating = fields.Float(
        "Reader Average Rating",
        digits=(14, 4),  # Optional precision decimals,
    )
    author_ids = fields.Many2many("res.partner", string="Authors")
    cost_price = fields.Float("Book Cost", digits=(3, 2))
    currency_id = fields.Many2one("res.currency", string="Currency")
    retail_price = fields.Monetary("Retail Price", currency_field="currency_id")
    publisher_id = fields.Many2one(
        "res.partner", string="Publisher", ondelete="set null", context={}, domain=[]
    )
    category_id = fields.Many2one("library.book.category")
    age_days = fields.Integer(
        string="Days Since Release",
        compute="_compute_age",
        inverse="_inverse_age",
        search="_search_age",
        store=False,
        compute_sudo=True,
    )
    publisher_city = fields.Char(
        "Publisher City", related="publisher_id.city", readonly=True
    )
    ref_doc_id = fields.Reference(
        selection="_referencable_models", string="Reference Document"
    )

    manager_remarks = fields.Text("Manager Remark")

    # Method to present name like "Moby Dick (1851-10-18)"
    @api.depends("name", "date_release")
    def _compute_display_name(self):
        for record in self:
            if record.date_release:
                record.display_name = f"{record.name} ({record.date_release})"
            else:
                record.display_name = record.name

    @api.model
    def _search_display_name(self, operator, value):
        if operator in ("ilike", "like", "=ilike", "=like", "="):
            return ["|", ("name", operator, value), ("author_ids.name", operator, value)]
        return ["&", ("name", operator, value), ("author_ids.name", operator, value)]

    _name_uniq = models.Constraint("UNIQUE (name)", "Book title must be unique.")
    _positive_page = models.Constraint(
        "CHECK (pages >= 0)", "No of pages must be positive"
    )

    @api.constrains("date_release")
    def _check_release_date(self):
        for record in self:
            if record.date_release and record.date_release > fields.Date.today():
                raise ValidationError("Release date must be in the past")

    # Compute method to calculate the age of the book in days
    @api.depends("date_release")
    def _compute_age(self):
        today = fields.Date.today()
        for book in self:
            if book.date_release:
                delta = today - book.date_release
                book.age_days = delta.days
            else:
                book.age_days = 0

    # Inverse method to set the release date based on the age in days
    def _inverse_age(self):
        today = fields.Date.today()
        for book in self.filtered("date_release"):
            d = today - timedelta(days=book.age_days)
            book.date_release = d

    # Search method to allow searching books by age in days
    def _search_age(self, operator, value):
        today = fields.Date.today()
        value_days = timedelta(days=value)
        value_date = today - value_days
        # convert the operator:
        # book with age > value have a date < value_date
        operator_map = {
            ">": "<",
            ">=": "<=",
            "<": ">",
            "<=": ">=",
        }
        new_op = operator_map.get(operator, operator)
        return [("date_release", new_op, value_date)]

    # Adding helper method to dynamically build a list of selectable target models
    @api.model
    def _referencable_models(self):
        models = self.env["ir.model"].search([("field_id.name", "=", "message_ids")])
        return [(x.model, x.name) for x in models]

    # Check state is allowed
    @api.model
    def is_allowed_transition(self, old_state, new_state):
        allowed = [
            ("draft", "available"),
            ("available", "borrowed"),
            ("borrowed", "available"),
            ("available", "lost"),
            ("borrowed", "lost"),
            ("lost", "available"),
        ]
        return (old_state, new_state) in allowed

    # Change the state of some books to a new state that is passed as an argument
    def change_state(self, new_state):
        for book in self:
            if book.is_allowed_transition(book.state, new_state):
                book.state = new_state
            else:
                msg = ("Moving from %s to %s is not allowed") % (book.state, new_state)
                raise UserError(msg)

    # Change the book state by calling the change_state method
    def make_available(self):
        self.change_state("available")

    def make_borrowed(self):
        self.change_state("borrowed")

    def make_lost(self):
        self.change_state("lost")

    def log_all_library_members(self):
        # This is an empty recordset of model library.member
        library_member_model = self.env["library.member"]
        all_members = library_member_model.sudo().search([])
        print("ALL MEMBERS:", all_members)
        return True

    def find_book(self):
        domain = [
            "|",
            "&",
            ("name", "ilike", "Book Name"),
            ("category_id.name", "ilike", "Category Name"),
            "&",
            ("name", "ilike", "Book Name 2"),
            ("category_id.name", "ilike", "Category Name 2"),
        ]

        book = self.search(domain)

    def find_partner(self):
        PartnerObj = self.env["res.partner"]
        domain = [
            "&",
            ("name", "ilike", "Parth Gajjar"),
            ("company_id.name", "=", "Odoo"),
        ]
        partner = PartnerObj.search(domain)

    @api.model
    def book_with_multiple_authors(self, all_books):
        return all_books.filter(lambda b: len(b.author_ids) > 1)

    @api.model
    def get_authors_name(self, books):
        return books.mapped("author_ids.name")

    def sort_books_by_date(self, books):
        return books.sorted(key="date_release")

    def change_release_date(self, books, new_date):
        for book in books:
            book.date_release = new_date

    def combine_books(self):
        available = self.search([("state", "=", "available")])
        recent = self.search(
            [("date_release", ">", fields.Date.today() - timedelta(days=365))]
        )
        union = available | recent  # no duplicates
        intersection = available & recent
        concat = available + recent  # keeps order/duplicates
        return {
            "union": union,
            "intersection": intersection,
            "concat": concat,
        }

    # Extend create() method
    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.user.has_group("my_library.group_librarian"):
            if any("manager_remarks" in vals for vals in vals_list):
                raise UserError("You are not allowed to modify manager_remarks")
        return super().create(vals_list)

    def write(self, values):
        if not self.env.user.has_group("my_library.group_librarian"):
            if "manager_remarks" in values:
                raise UserError("You are not allowed to modify manager_remarks")
        return super().write(values)

    @api.model
    def books_by_category(self):
        groups = self._read_group(
            [("category_id", "!=", False)],
            ["category_id"],
            ["pages:sum"],
        )
        return [
            {
                "category_id": category.id if category else False,
                "pages": pages or 0,
            }
            for category, pages in groups
        ]

    # Increase book price by 10$
    @api.model
    def _update_book_price(self):
        all_books = self.search([])
        for book in all_books:
            book.cost_price += 10


class ResPartner(models.Model):
    _inherit = "res.partner"
    _order = "name"
    authored_book_ids = fields.Many2many("library.book", string="Authored Books")
    count_books = fields.Integer(
        "Number of Authored Books", compute="_compute_count_books"
    )

    # Compute book count
    @api.depends("authored_book_ids")
    def _compute_count_books(self):
        for r in self:
            r.count_books = len(r.authored_book_ids)


class LibraryMember(models.Model):
    _name = "library.member"
    _description = "Library Member"
    _inherits = {"res.partner": "partner_id"}
    partner_id = fields.Many2one("res.partner", ondelete="cascade", required=True)
    date_start = fields.Date("Member Since")
    date_end = fields.Date("Termination Date")
    member_number = fields.Char()
    date_of_birth = fields.Date("Date of birth")
