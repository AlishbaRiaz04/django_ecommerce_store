# Simple E-Commerce Store

A Django store with a product catalog, a session-based cart that works without login, checkout (Cash on Delivery and a basic card option), user accounts with order history, order confirmation emails, and an admin panel for managing products and orders.

Built with Django 5.2, server-rendered templates, and PostgreSQL 18.

## Features

- Product catalog with categories and images
- Session-based cart (no login required): add, update quantity, and remove
- Stock checks in the cart and again at checkout
- Checkout with Cash on Delivery and a basic card payment stub
- Stock is reduced safely inside a database transaction to prevent partially created orders
- Order confirmation emails (console, Mailtrap, or real SMTP)
- User accounts: register, login, and logout
- Order history for logged-in users (each user sees only their own orders)
- Customized admin: list columns, filters, search, inline order items, and bulk actions
- Automated tests for cart, checkout, forms, views, emails, order history, and admin functionality
- Duplicate checkout protection using a unique checkout token
- Order status workflow with validated transitions (Pending → Shipped → Delivered, or Pending → Cancelled)
- Cancelling an order restores the purchased product quantities to stock
- Admin order actions use the same business logic as the application

## Tech stack

- Python 3.10+
- Django 5.2
- PostgreSQL 18 (database)
- Psycopg 3 (PostgreSQL adapter)
- Pillow (image uploads)
- python-decouple (settings from a `.env` file)

## Project structure

```text
config/              Project settings and root URLs
store/               Main application
    models.py        Category, Product, Order, OrderItem
    cart.py          Session-based Cart class
    views.py         Catalog, cart, checkout, accounts, order history
    forms.py         Checkout form
    emails.py        Order confirmation email
    admin.py         Admin customization
    services.py     Order status transitions and cancellation logic
    context_processors.py  Cart count context processor
    tests/
        __init__.py
        base.py
        test_admin.py
        test_cart.py
        test_checkout.py
        test_forms.py
        test_views.py
    migrations/      Database migrations
    templates/store/ HTML templates
    static/store/    CSS
manage.py
requirements.txt
.env.example
```

## Getting started

1. **Clone the repository and enter the project folder**

   ```bash
   git clone https://github.com/AlishbaRiaz04/django_ecommerce_store.git
   cd django_ecommerce_store
   ```

2. **Create and activate a virtual environment**

   Windows PowerShell:

   ```powershell
   python -m venv venv
   venv\Scripts\Activate.ps1
   ```

   macOS / Linux:

   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Set up the PostgreSQL database**

   Make sure PostgreSQL is installed and its service is running.

   Create a database named `ecommerce_store` using pgAdmin or the PostgreSQL command line.

5. **Configure environment variables**

   Copy `.env.example` to `.env`.

   Windows PowerShell:

   ```powershell
   Copy-Item .env.example .env
   ```

   macOS / Linux:

   ```bash
   cp .env.example .env
   ```

   Open `.env` and configure your environment variables:

   ```env
   SECRET_KEY=your-secret-key
   DB_NAME=ecommerce_store
   DB_USER=postgres
   DB_PASSWORD=your-postgresql-password
   DB_HOST=localhost
   DB_PORT=5432
   ```

   Replace the placeholders with your own values. Make sure the PostgreSQL user has permission to access the database.

   Keep `.env` private and never commit it to Git.

6. **Apply database migrations**

   ```bash
   python manage.py migrate
   ```

7. **Create an admin user**

   ```bash
   python manage.py createsuperuser
   ```

8. **Run the development server**

   ```bash
   python manage.py runserver
   ```

   Open:

   - Store: http://127.0.0.1:8000/
   - Admin: http://127.0.0.1:8000/admin/

9. **Add sample data**

   In the admin panel, create a Category, then create a Product with an image. Uploaded images are saved in the `media/` directory.

## Email settings

Email settings are read from the `.env` file.

By default, the project uses Django's console email backend, so confirmation emails are printed in the terminal instead of being delivered.

Example `.env` configuration for an SMTP service (replace the placeholders with your own values):

```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=<smtp host>
EMAIL_PORT=<smtp port>
EMAIL_USE_TLS=True
EMAIL_HOST_USER=<smtp username>
EMAIL_HOST_PASSWORD=<smtp password or app password>
DEFAULT_FROM_EMAIL=My Store <noreply@mystore.local>
```

During development, a testing inbox such as Mailtrap's sandbox is a safe choice because it does not deliver emails to real recipients.

If the email server fails during checkout, the order is still placed and the customer sees a warning message.

## Running the tests

Run the complete test suite:

```bash
python manage.py test
```

Run an individual test module:

```bash
python manage.py test store.tests.test_cart
python manage.py test store.tests.test_checkout
python manage.py test store.tests.test_forms
python manage.py test store.tests.test_views
python manage.py test store.tests.test_admin
```

Tests use Django's temporary test database and an in-memory email backend, so your development data and real inbox are not affected.

## How the main pieces work

- **Cart:** Stored in `request.session` as `{product_id: quantity}`. Only product IDs and quantities are stored, so product names and prices are retrieved fresh from the database.
- **Orders:** `Order` holds delivery details, payment method, and status. Order status changes follow defined transitions: Pending can become Shipped or Cancelled, Shipped can become Delivered, and Delivered and Cancelled are terminal states.
- **Order items:** `OrderItem` copies the product name and unit price at purchase time, preserving historical order details if a product changes or is deleted.
- **Order total:** Calculated from order items rather than stored separately, avoiding inconsistencies.
- **Checkout:** Uses a unique checkout token to prevent the same checkout submission from creating multiple orders. Order creation, item creation, and stock reduction happen inside `transaction.atomic()`.
- **Inventory:** Product availability and stock are re-checked during checkout. Stock is reduced using `F()` expressions. When an order is cancelled, its item quantities are restored to stock inside a database transaction.
- **Deleting data:** A category cannot be deleted while it has products (`PROTECT`). Deleting a user or product preserves past order records (`SET_NULL`).
- **Admin:** Custom admin actions use the order transition service, keeping order status rules consistent whether an order is managed through the admin panel or application logic.

## Order workflow

Orders follow a controlled status workflow:

- Pending → Shipped
- Pending → Cancelled
- Shipped → Delivered

Delivered and Cancelled orders cannot transition to another status.

Order cancellation restores the quantities of the associated products to inventory. The transition is performed transactionally so that stock restoration and the status change succeed or fail together.

The same transition logic is used by the customized Django admin actions.

## Known limitations

- Guest orders do not appear in a user's order history later, even if the user registers with the same email address.
- Card payment is a stub; no real payment is processed.
- Checkout uses a unique token to prevent duplicate submissions. Database row-locking behavior depends on the configured database engine.
- Row locking with `select_for_update()` is ineffective on SQLite. It is supported by databases such as PostgreSQL and MySQL.
- `DEBUG` is enabled in the example development configuration, and media files are served by Django's development server. Production deployment requires appropriate security settings and dedicated static/media file serving.

## License

Learning project. Add a license if you plan to distribute or share the project.