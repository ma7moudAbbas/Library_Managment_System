from odoo import api, fields, models


class BookCategory(models.Model):
    _name = "library.book.category"
    _description = "Library Book Category"
    name = fields.Char("Category")
    parent_id = fields.Many2one(
        "library.book.category",
        string="Parent Category",
        ondelete="restrict",
        index=True,
    )
    child_ids = fields.One2many(
        "library.book.category", "parent_id", string="Child Categories"
    )
    _parent_store = True
    _parent_name = "parent_id"  # optional if field is 'parent_id'
    parent_path = fields.Char(index=True)
    email = fields.Char()
    description = fields.Text()

    def create_categories(self):
        categ1 = {
            "name": "Child category 1",
            "description": "Description for child 1",
            "email": "Description for parent category",
        }

        categ2 = {"name": "Child category 2", "description": "Description for child 2"}

        parent_category_val = {
            "name": "Parent category",
            "email": "Description for parent category",
            "child_ids": [
                (0, 0, categ1),
                (0, 0, categ2),
            ],
        }

        multiple_records = self.env["library.book.category"].create([categ1, categ2])
