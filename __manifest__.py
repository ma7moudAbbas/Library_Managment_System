{
    "name": "Library Management System",
    "summary": "Manage library books, categories and members",
    "description": """
        Library Management System
        =========================
        Odoo 20 addon for managing library books, categories, and members.
    """,
    "author": "Mahmoud Abbas Mohamed",
    "website": "http://www.ma7moudAbbas.com",
    "category": "Services/Library",
    "version": "20.0.1.0.0",
    "license": "LGPL-3",
    "depends": ["base"],
    "data": [
        "security/groups.xml",
        "security/ir.access.csv",
        "views/library_book.xml",
        "views/library_book_categ.xml",
        "data/data.xml",
    ],
    "demo": [
        "data/demo.xml",
    ],
}
