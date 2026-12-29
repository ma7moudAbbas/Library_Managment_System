from datetime import date, timedelta

from psycopg2 import IntegrityError

from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase
from odoo.tools import mute_logger


class TestLibraryBook(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Book = cls.env["library.book"]
        cls.Category = cls.env["library.book.category"]
        cls.Partner = cls.env["res.partner"]
        cls.category = cls.Category.create({"name": "Unit Test Category"})
        cls.author = cls.Partner.create({"name": "Unit Test Author"})
        cls.plain_user = cls.env["res.users"].with_context(no_reset_password=True).create(
            {
                "name": "Plain Library User",
                "login": "plain_library_user_test",
                "email": "plain_library_user@example.com",
                "group_ids": [(6, 0, [cls.env.ref("base.group_user").id])],
            }
        )

    def _create_book(self, **vals):
        values = {
            "name": "Unit Test Book",
            "short_name": "unit-test-book",
            "pages": 100,
            "date_release": date(2020, 1, 1),
            "category_id": self.category.id,
        }
        values.update(vals)
        return self.Book.create(values)

    def test_display_name_with_release_date(self):
        book = self._create_book(
            name="Moby Dick",
            short_name="moby-dick",
            date_release=date(1851, 10, 18),
        )
        self.assertEqual(book.display_name, "Moby Dick (1851-10-18)")

    def test_display_name_without_release_date(self):
        book = self._create_book(
            name="Untitled Book", short_name="untitled", date_release=False
        )
        self.assertEqual(book.display_name, "Untitled Book")

    def test_name_search_by_title_and_author(self):
        book = self._create_book(
            name="Searchable Title",
            short_name="searchable-title",
            author_ids=[(6, 0, [self.author.id])],
        )
        self.assertIn(book.id, [rec_id for rec_id, _name in self.Book.name_search("Searchable")])
        self.assertIn(book.id, [rec_id for rec_id, _name in self.Book.name_search("Unit Test Author")])

    def test_unique_book_title(self):
        self._create_book(name="Unique Title", short_name="unique-title")
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.cr.savepoint():
            self._create_book(name="Unique Title", short_name="unique-title-2")

    def test_negative_pages_rejected(self):
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.cr.savepoint():
            self._create_book(
                name="Negative Pages", short_name="negative-pages", pages=-1
            )

    def test_zero_pages_allowed(self):
        book = self._create_book(
            name="Zero Pages", short_name="zero-pages", pages=0
        )
        self.assertEqual(book.pages, 0)

    def test_future_release_date_rejected(self):
        with self.assertRaises(ValidationError):
            self._create_book(
                name="Future Book",
                short_name="future-book",
                date_release=date.today() + timedelta(days=5),
            )

    def test_borrowed_state_workflow(self):
        book = self._create_book(name="Borrowable Book", short_name="borrowable")
        book.make_available()
        self.assertEqual(book.state, "available")
        book.make_borrowed()
        self.assertEqual(book.state, "borrowed")
        book.make_available()
        self.assertEqual(book.state, "available")

    def test_invalid_state_transition(self):
        book = self._create_book(name="Draft Book", short_name="draft-book")
        self.assertEqual(book.state, "draft")
        with self.assertRaises(UserError):
            book.make_lost()

    def test_manager_remarks_protected_for_plain_user(self):
        book = self._create_book(name="Protected Book", short_name="protected-book")
        with self.assertRaises(UserError):
            book.with_user(self.plain_user).write({"manager_remarks": "Not allowed"})

    def test_manager_remarks_allowed_for_librarian(self):
        book = self._create_book(name="Managed Book", short_name="managed-book")
        book.with_user(self.env.ref("base.user_admin")).write(
            {"manager_remarks": "Allowed"}
        )
        self.assertEqual(book.manager_remarks, "Allowed")

    def test_age_days_compute_inverse_and_search(self):
        book = self._create_book(
            name="Aged Book",
            short_name="aged-book",
            date_release=date.today() - timedelta(days=3),
        )
        self.assertEqual(book.age_days, 3)
        book.age_days = 10
        self.assertEqual(book.date_release, date.today() - timedelta(days=10))
        found = self.Book.search(
            [("age_days", ">=", 10), ("id", "=", book.id)]
        )
        self.assertEqual(found, book)

    def test_books_by_category_aggregates_pages(self):
        self._create_book(name="Aggregate One", short_name="agg-one", pages=100)
        self._create_book(name="Aggregate Two", short_name="agg-two", pages=200)
        groups = self.Book.books_by_category()
        matching = [g for g in groups if g["category_id"] == self.category.id]
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0]["pages"], 300)

    def test_partner_authored_book_count(self):
        book = self._create_book(
            name="Authored Book",
            short_name="authored-book",
            author_ids=[(6, 0, [self.author.id])],
        )
        self.assertIn(book, self.author.authored_book_ids)
        self.assertEqual(self.author.count_books, 1)
