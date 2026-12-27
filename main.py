import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3

# Connect to the database
conn = sqlite3.connect("products.db")
conn.execute("PRAGMA foreign_keys = ON")

# Create database tables
conn.execute("""
CREATE TABLE IF NOT EXISTS categories (
    categoryId INTEGER PRIMARY KEY,
    categoryName TEXT NOT NULL
)
""")

conn.execute("""
CREATE TABLE IF NOT EXISTS products (
    productId INTEGER PRIMARY KEY AUTOINCREMENT,
    productName TEXT NOT NULL,
    description TEXT NOT NULL,
    productImage TEXT,
    categoryId INTEGER NOT NULL,
    FOREIGN KEY (categoryId) REFERENCES categories(categoryId)
)
""")

categories = [
    (1, "Graphic Templates"),
    (2, "Images"),
    (3, "Design Resources")
]

conn.executemany(
    "INSERT OR IGNORE INTO categories VALUES (?, ?)",
    categories
)
conn.commit()


# Add Product function
def add_product():
    name = name_entry.get().strip()
    description = description_entry.get("1.0", tk.END).strip()
    image = image_entry.get().strip()
    category = category_box.current() + 1

    if not name or not description:
        messagebox.showerror(
            "Error",
            "Please enter product name and description."
        )
        return

    conn.execute("""
        INSERT INTO products
        (productName, description, productImage, categoryId)
        VALUES (?, ?, ?, ?)
    """, (name, description, image, category))

    conn.commit()

    messagebox.showinfo(
        "Success",
        "Product added successfully!"
    )

    name_entry.delete(0, tk.END)
    description_entry.delete("1.0", tk.END)
    image_entry.delete(0, tk.END)

# Browse Products function
def browse_products():
    browse_window = tk.Toplevel(root)
    browse_window.title("Browse Digital Products")
    browse_window.geometry("850x450")

    tk.Label(
        browse_window,
        text="Available Digital Products",
        font=("Arial", 18, "bold")
    ).pack(pady=15)

    columns = ("ID", "Name", "Category", "Description")

    table = ttk.Treeview(
        browse_window,
        columns=columns,
        show="headings",
        height=12
    )

    for column in columns:
        table.heading(column, text=column)

    table.column("ID", width=60)
    table.column("Name", width=210)
    table.column("Category", width=180)
    table.column("Description", width=350)

    table.pack(fill="both", expand=True, padx=15, pady=10)

    # Get products from database
    products = conn.execute("""
        SELECT p.productId, p.productName,
               c.categoryName, p.description
        FROM products p
        JOIN categories c
        ON p.categoryId = c.categoryId
        ORDER BY p.productId DESC
    """).fetchall()

    for product in products:
        table.insert("", tk.END, values=product)

    if not products:
        tk.Label(
            browse_window,
            text="No products available."
        ).pack(pady=10)
# Create application window
root = tk.Tk()
root.title("Digital Products Management System")
root.geometry("500x550")
root.resizable(False, False)

tk.Label(
    root,
    text="Add Digital Product",
    font=("Arial", 18, "bold")
).pack(pady=20)

tk.Label(root, text="Product Name").pack()
name_entry = tk.Entry(root, width=45)
name_entry.pack(pady=5)

tk.Label(root, text="Description").pack()
description_entry = tk.Text(root, width=34, height=4)
description_entry.pack(pady=5)

tk.Label(root, text="Product Image Path").pack()
image_entry = tk.Entry(root, width=45)
image_entry.pack(pady=5)

tk.Label(root, text="Category").pack()
category_box = ttk.Combobox(
    root,
    values=[item[1] for item in categories],
    state="readonly",
    width=42
)
category_box.current(0)
category_box.pack(pady=5)

tk.Button(
    root,
    text="Add Product",
    command=add_product,
    bg="#176B9A",
    fg="white",
    font=("Arial", 12, "bold"),
    width=20
).pack(pady=25)
tk.Button(
    root,
    text="Browse Products",
    command=browse_products,
    bg="#247A53",
    fg="white",
    font=("Arial", 12, "bold"),
    width=20
).pack(pady=5)
root.mainloop()
conn.close()