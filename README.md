# Kafka Learning Project — Phase 1: Order Service API

A step-by-step learning project for building production-style REST APIs with
**Django REST Framework**, **MySQL**, and **Swagger (OpenAPI)**.

---

## Project Structure

```text
kafka_demo/
│
├── README.md                    ← You are here
│
└── order_service/
    │
    ├── manage.py                ← Django's CLI utility
    ├── requirements.txt         ← All Python dependencies
    │
    ├── order_service/           ← Project-level configuration package
    │     ├── settings.py        ← All project settings (DB, DRF, Swagger, etc.)
    │     ├── urls.py            ← Root URL router (admin + api + swagger)
    │     ├── asgi.py            ← ASGI entry point (async servers)
    │     ├── wsgi.py            ← WSGI entry point (Gunicorn, uWSGI)
    │     └── __init__.py
    │
    └── orders/                  ← The Order Management Django app
          ├── migrations/        ← Auto-generated database schema migrations
          │     └── 0001_initial.py
          ├── admin.py           ← Django Admin registration & configuration
          ├── apps.py            ← App metadata (name, verbose_name)
          ├── models.py          ← Order database model (ORM class → MySQL table)
          ├── serializers.py     ← JSON ↔ Python conversion + validation
          ├── views.py           ← HTTP request handlers (DRF generic views)
          ├── urls.py            ← App-level URL patterns
          ├── tests.py           ← Unit/integration tests (Phase 1 placeholder)
          └── __init__.py
```

---

## Tech Stack

| Technology | Version | Purpose |
|---|---|---|
| Python | 3.12+ | Programming language |
| Django | 6.x | Web framework, ORM, Admin |
| Django REST Framework | 3.x | REST API toolkit |
| mysqlclient | 2.x | MySQL database driver |
| drf-spectacular | 0.x | OpenAPI 3.0 / Swagger documentation |
| MySQL | 8.x | Relational database |

---

## Quick Start

### 1. Clone and navigate to the project

```bash
cd kafka_demo/order_service
```

### 2. Activate the virtual environment

```bash
# Windows (PowerShell)
..\..\order_service_env\Scripts\Activate.ps1

# Windows (Command Prompt)
..\..\order_service_env\Scripts\activate.bat

# macOS / Linux
source ../../order_service_env/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your MySQL credentials

Open `order_service/settings.py` and update the `DATABASES` section:

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": "kafka_demo_db",
        "USER": "your_mysql_username",      # ← Change this
        "PASSWORD": "your_mysql_password",  # ← Change this
        "HOST": "127.0.0.1",
        "PORT": "3306",
    }
}
```

### 5. Run database migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create a Django Admin superuser

```bash
python manage.py createsuperuser
```

### 7. Start the development server

```bash
python manage.py runserver
```

---

## API Endpoints

Base URL: `http://127.0.0.1:8000`

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/orders/` | List all orders |
| `POST` | `/api/orders/` | Create a new order |
| `GET` | `/api/orders/{id}/` | Retrieve order by ID |
| `PUT` | `/api/orders/{id}/` | Full update (all fields required) |
| `PATCH` | `/api/orders/{id}/` | Partial update (only provided fields) |
| `DELETE` | `/api/orders/{id}/` | Delete an order |

---

## Swagger / API Documentation

| URL | Description |
|---|---|
| `http://127.0.0.1:8000/api/docs/` | **Swagger UI** — Interactive API explorer (recommended) |
| `http://127.0.0.1:8000/api/redoc/` | ReDoc — Elegant read-only documentation |
| `http://127.0.0.1:8000/api/schema/` | Raw OpenAPI 3.0 JSON schema |

---

## Django Admin

URL: `http://127.0.0.1:8000/admin/`

Login with the superuser credentials you created in step 6.
Use Admin to verify inserted records, browse orders, and manage data.

---

## Sample API Usage

### Create an Order (curl)

```bash
curl -X POST http://127.0.0.1:8000/api/orders/ \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "Alice Johnson",
    "product_name": "Mechanical Keyboard",
    "quantity": 2,
    "amount": "149.99"
  }'
```

### Expected Response (HTTP 201 Created)

```json
{
  "id": 1,
  "customer_name": "Alice Johnson",
  "product_name": "Mechanical Keyboard",
  "quantity": 2,
  "amount": "149.99",
  "created_at": "2024-01-15T10:30:00Z"
}
```

---

## Project Phases

| Phase | Status | Description |
|---|---|---|
| Phase 1 | ✅ Complete | Django REST Framework + MySQL + Swagger |
| Phase 2 | 🔜 Upcoming | Kafka Producer — Publish order events |
| Phase 3 | 🔜 Upcoming | Kafka Consumer — Process order events |
| Phase 4 | 🔜 Upcoming | Kafka error handling, DLQ, retry logic |

---

## Common Troubleshooting

### `Can't connect to MySQL server`
- Ensure MySQL is running
- Check `HOST` and `PORT` in `settings.py`

### `Access denied for user`
- Verify `USER` and `PASSWORD` in `settings.py`

### `Unknown database 'kafka_demo_db'`
- Create the database: `CREATE DATABASE kafka_demo_db;` in MySQL shell

### `ModuleNotFoundError: No module named 'MySQLdb'`
- Activate the virtual environment and run: `pip install mysqlclient`
