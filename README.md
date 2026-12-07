# Simple E-Commerce Store

A Django store with a product catalog, a session-based cart that works without login, checkout (Cash on Delivery and a basic card option), user accounts with order history, an order confirmation email, and an admin panel for managing products and orders.

Built with Django 5.2 (LTS), server-rendered templates, and SQLite.

## Features

- Product catalog with categories and images
- Session-based cart (no login required): add, update quantity, remove
- Stock checks in the cart and again at checkout
- Checkout with Cash on Delivery and a payment stub
- Stock is reduced safely inside a database transaction (an order is never half-created)
- Order confirmation email (console, Mailtrap, or real SMTP)
- User accounts: register, login, logout
- Order history for logged-in users (each user sees only their own orders)
- Customized admin: list columns, filters, search, inline order items, bulk actions
- Automated tests for the cart, checkout, email, order history, and admin

## Tech stack

- Python 3.10+
- Django 5.2
- Pillow (image uploads)
- python-decouple (settings from a `.env` file)
- SQLite (default database)

## Project structure

```
config/          project settings and root URLs
store/           the main app
    models.py        Category, Product, Order, OrderItem
    cart.py          session-based Cart class
    views.py         catalog, cart, checkout, accounts, order history
    forms.py         checkout form
    emails.py        order confirmation email
    admin.py         admin customization
    tests.py         automated tests
    templates/store/ HTML templates
    static/store/    CSS
manage.py
requirements.txt
```

## Getting started

1. **Clone the repository and enter the folder**

   ```
   git clone https://github.com/AlishbaRiaz04/django_ecommerce_store
   cd django_ecommerce_store
   ```

2. **Create and activate a virtual environment**

   ```
   python -m venv venv
   venv\Scripts\activate        # Windows
   source venv/bin/activate     # macOS / Linux
   ```

3. **Install dependencies**

   ```
   pip install -r requirements.txt
   ```

4. **Create a `.env` file** next to `manage.py` (see "Email settings" below). For a first run, you can leave it empty, and emails will print in the terminal.

5. **Apply migrations**

   ```
   python manage.py migrate
   ```

6. **Create an admin user**

   ```
   python manage.py createsuperuser
   ```

7. **Run the server**

   ```
   python manage.py runserver
   ```

   Open http://127.0.0.1:8000/ for the store and http://127.0.0.1:8000/admin/ for the admin.

8. **Add sample data**: in the admin, create a Category, then a Product with an image. Uploaded images are saved in the `media/` folder.

## Email settings

Email settings are read from a `.env` file, which is never committed to Git. Without a `.env`, the project uses the console backend, and the confirmation email prints in the terminal.

Example `.env` for an SMTP service (replace every placeholder with your own values):

```
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=<smtp host>
EMAIL_PORT=<smtp port>
EMAIL_USE_TLS=True
EMAIL_HOST_USER=<smtp username>
EMAIL_HOST_PASSWORD=<smtp password or app password>
DEFAULT_FROM_EMAIL=My Store <noreply@mystore.local>
```

During development, a testing inbox such as Mailtrap's sandbox is a safe choice, because it never delivers mail to real people. If a mail server fails, the order is still placed and the customer sees a warning message.

## Running the tests

```
python manage.py test
```

Tests use a temporary database and an in-memory email backend, so your real data and inbox are never touched.

## How the main pieces work

- **Cart:** stored in `request.session` as `{product_id: quantity}`. Only ids and quantities are stored, so names and prices always come fresh from the database.
- **Orders:** `Order` holds delivery details, payment method, and status. `OrderItem` copies the product name and unit price at purchase time, so old orders stay correct if a product changes or is deleted.
- **Order total:** calculated from the items, not stored, so it can never go out of sync.
- **Checkout:** runs in `transaction.atomic()`. Products are locked, stock is re-checked, and stock is reduced with `F()` expressions.
- **Deleting data:** a category cannot be deleted while it has products (`PROTECT`). Deleting a user or a product keeps past orders (`SET_NULL`).

## Known limitations

- Orders placed as a guest do not appear in a user's history later, even with the same email.
- The card payment is a stub, and no real payment is processed.
- Row locking is a no-op on SQLite. It takes effect on PostgreSQL or MySQL.
- `DEBUG` is on and media files are served by Django's development server, so this setup is for development, not production.

## License

Learning project. Add a license here if you plan to share it.
