import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import shutil
from pathlib import Path
from uuid import uuid4
from PIL import Image, ImageTk, ImageOps

# Keep the database in the same folder as this Python file.
APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "products.db"
IMAGES_DIR = APP_DIR / "images"
IMAGES_DIR.mkdir(exist_ok=True)


def resolve_image_path(image_path):
    """Support new portable relative paths and existing absolute image paths."""
    if not image_path:
        return None
    path = Path(image_path)
    return path if path.is_absolute() else APP_DIR / path

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

# Create database tables if they do not exist.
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
    (3, "Design Resources"),
]
conn.executemany(
    "INSERT OR IGNORE INTO categories (categoryId, categoryName) VALUES (?, ?)",
    categories,
)
conn.commit()


def add_product():
    """Validate inputs, copy an image into images/, and save the product."""
    name = name_entry.get().strip()
    description = description_entry.get("1.0", tk.END).strip()
    chosen_image = image_entry.get().strip()
    category_id = categories[category_box.current()][0]

    if not name or not description:
        messagebox.showerror("Error", "Please enter product name and description.")
        return

    # Store a relative image path so this project works on another computer.
    saved_image_path = ""
    copied_image = None
    if chosen_image:
        source = resolve_image_path(chosen_image)
        if not source.is_file():
            messagebox.showerror("Error", "The selected image file does not exist.")
            return

        try:
            if source.suffix.lower() not in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
                raise ValueError("Unsupported image format")

            # Check that the file really is an image before copying it.
            with Image.open(source) as check_image:
                check_image.verify()

            copied_image = IMAGES_DIR / f"{uuid4().hex}{source.suffix.lower()}"
            shutil.copy2(source, copied_image)
            saved_image_path = copied_image.relative_to(APP_DIR).as_posix()
        except (OSError, ValueError) as error:
            messagebox.showerror("Error", f"Cannot save the selected image: {error}")
            return

    try:
        conn.execute("""
            INSERT INTO products (productName, description, productImage, categoryId)
            VALUES (?, ?, ?, ?)
        """, (name, description, saved_image_path, category_id))
        conn.commit()
    except sqlite3.Error as error:
        conn.rollback()
        if copied_image is not None:
            copied_image.unlink(missing_ok=True)
        messagebox.showerror("Database Error", f"Could not add product: {error}")
        return

    messagebox.showinfo("Success", "Product added successfully!")
    name_entry.delete(0, tk.END)
    description_entry.delete("1.0", tk.END)
    image_entry.delete(0, tk.END)
    image_preview_label.config(image="", text="Image Preview")
    image_preview_label.image = None


def browse_products():
    """Display saved products and open their details on a double-click."""
    browse_window = tk.Toplevel(root)
    browse_window.title("Browse Digital Products")
    browse_window.geometry("900x500")

    tk.Label(
        browse_window,
        text="Available Digital Products",
        font=("Arial", 18, "bold"),
    ).pack(pady=(15, 5))

    tk.Label(
        browse_window,
        text="Double-click a product to view its image and details",
        fg="#555555",
    ).pack(pady=(0, 10))

    columns = ("ID", "Name", "Category", "Description")
    table_frame = ttk.Frame(browse_window)
    table_frame.pack(fill="both", expand=True, padx=15, pady=10)

    table = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)
    scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scrollbar.set)

    for column in columns:
        table.heading(column, text=column)

    table.column("ID", width=60, anchor="center", stretch=False)
    table.column("Name", width=210)
    table.column("Category", width=180)
    table.column("Description", width=350)

    table.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    # Include the image path so it can be used in the details window.
    products = conn.execute("""
        SELECT p.productId, p.productName, c.categoryName,
               p.description, p.productImage
        FROM products AS p
        JOIN categories AS c ON p.categoryId = c.categoryId
        ORDER BY p.productId DESC
    """).fetchall()

    # Map each table row to its full product record.
    product_data = {}
    for product in products:
        product_id, name, category, description, image_path = product
        row_id = str(product_id)
        table.insert(
            "", tk.END,
            iid=row_id,
            values=(product_id, name, category, description),
        )
        product_data[row_id] = product

    if not products:
        tk.Label(browse_window, text="No products available.").pack(pady=5)

    def show_product_details(event):
        """Show the selected product's image and information."""
        row_id = table.identify_row(event.y)
        if not row_id or row_id not in product_data:
            return

        product_id, name, category, description, image_path = product_data[row_id]

        details_window = tk.Toplevel(browse_window)
        details_window.title("Product Details")
        details_window.geometry("500x510")
        details_window.resizable(False, False)

        tk.Label(
            details_window,
            text=name,
            font=("Arial", 18, "bold"),
            wraplength=460,
        ).pack(pady=(18, 10))

        image_frame = tk.Frame(
            details_window, width=340, height=190, bg="#eeeeee"
        )
        image_frame.pack(pady=10)
        image_frame.pack_propagate(False)

        image_label = tk.Label(
            image_frame, text="No image available.", bg="#eeeeee", fg="#555555"
        )
        image_label.pack(fill="both", expand=True)

        if image_path:
            try:
                # Older records may reference files that have moved or been deleted.
                with Image.open(resolve_image_path(image_path)) as source:
                    image = source.convert("RGB")

                # Pad instead of cropping to keep the full product image visible.
                image = ImageOps.pad(
                    image,
                    (340, 190),
                    method=Image.Resampling.LANCZOS,
                    color="#eeeeee",
                )
                photo = ImageTk.PhotoImage(image)
                image_label.config(image=photo, text="")
                image_label.image = photo  # Prevent Tkinter from losing the photo.
            except (OSError, ValueError):
                image_label.config(text="Product image not found.", fg="red")

        tk.Label(
            details_window,
            text=f"Product ID: {product_id}",
            font=("Arial", 11),
        ).pack(pady=5)

        tk.Label(
            details_window,
            text=f"Category: {category}",
            font=("Arial", 12, "bold"),
        ).pack(pady=5)

        tk.Label(
            details_window,
            text=description,
            font=("Arial", 11),
            wraplength=440,
            justify="center",
        ).pack(padx=20, pady=12)

        tk.Button(
            details_window,
            text="Close",
            command=details_window.destroy,
            width=15,
        ).pack(pady=8)

    table.bind("<Double-1>", show_product_details)


def choose_product_image():
    """Choose an image and show a 220 x 125 pixel preview."""
    file_path = filedialog.askopenfilename(
        title="Select Product Image",
        filetypes=[("Image Files", "*.png *.jpg *.jpeg *.gif *.webp")],
    )
    if not file_path:
        return

    try:
        with Image.open(file_path) as selected_image:
            image = selected_image.convert("RGB")

        # Fill the preview area without stretching the image.
        image = ImageOps.fit(
            image,
            (220, 125),
            method=Image.Resampling.LANCZOS,
        )
        photo = ImageTk.PhotoImage(image)

        image_entry.delete(0, tk.END)
        image_entry.insert(0, file_path)
        image_preview_label.config(image=photo, text="")
        image_preview_label.image = photo  # Keep a reference to the image.

    except (OSError, ValueError):
        messagebox.showerror("Error", "Cannot open the selected image.")


# Create application window.
root = tk.Tk()
root.title("Digital Products Management System")
root.geometry("500x750")
root.resizable(False, False)

tk.Label(
    root, text="Add Digital Product", font=("Arial", 18, "bold")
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

tk.Button(
    root, text="Choose Image", command=choose_product_image,
    bg="#555555", fg="white", width=18
).pack(pady=5)

# Fixed-size preview area; unlike a text label, its dimensions are pixels.
preview_frame = tk.Frame(root, width=220, height=125, bg="#eeeeee")
preview_frame.pack(pady=10)
preview_frame.pack_propagate(False)
image_preview_label = tk.Label(
    preview_frame, text="Image Preview", bg="#eeeeee", fg="#555555"
)
image_preview_label.pack(fill="both", expand=True)

tk.Label(root, text="Category").pack()
category_box = ttk.Combobox(
    root, values=[item[1] for item in categories], state="readonly", width=42
)
category_box.current(0)
category_box.pack(pady=5)

tk.Button(
    root, text="Add Product", command=add_product,
    bg="#176B9A", fg="white", font=("Arial", 12, "bold"), width=20
).pack(pady=15)

tk.Button(
    root, text="Browse Products", command=browse_products,
    bg="#247A53", fg="white", font=("Arial", 12, "bold"), width=20
).pack(pady=5)

root.mainloop()
conn.close()
