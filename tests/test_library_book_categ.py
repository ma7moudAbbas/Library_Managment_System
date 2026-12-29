from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestLibraryBookCategory(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Category = cls.env["library.book.category"]

    def test_parent_child_hierarchy(self):
        parent = self.Category.create({"name": "Parent Category"})
        child = self.Category.create(
            {"name": "Child Category", "parent_id": parent.id}
        )
        self.assertIn(child, parent.child_ids)
        self.assertIn(str(parent.id), child.parent_path.split("/"))

    def test_self_parent_recursion_rejected(self):
        category = self.Category.create({"name": "Loop Category"})
        with self.assertRaises(UserError):
            category.write({"parent_id": category.id})

    def test_indirect_recursion_rejected(self):
        parent = self.Category.create({"name": "Root Category"})
        child = self.Category.create(
            {"name": "Nested Category", "parent_id": parent.id}
        )
        with self.assertRaises(UserError):
            parent.write({"parent_id": child.id})
