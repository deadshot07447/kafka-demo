# Kafka Learning Project

A step-by-step, incrementally built project for learning **Django REST Framework**, **MySQL**, **Apache Kafka**, and **event-driven architecture** — from a clean REST API all the way to a fully working producer-consumer pipeline.

---

## Project Structure

```text
kafka_demo/
│
├── README.md
├── .gitignore
│
├── order_service/                        ← Django project (Phase 1 & 2)
│   │
│   ├── manage.py
│   ├── requirements.txt
│   ├── .env                              ← Your credentials (gitignored)
│   ├── .env.example                      ← Template — copy to .env
│   │
│   ├── order_service/                    ← Project-level configuration
│   │     ├── settings.py                 ← DB, DRF, Swagger, Kafka settings
│   │     ├── urls.py                     ← Root URL router
│   │     ├── asgi.py
│   │     ├── wsgi.py
│   │     └── __init__.py
│   │
│   └── orders/                           ← Order Management Django app
│         ├── migrations/
│         │     └── 0001_initial.py
│         ├── kafka_producer.py           ← Kafka event publisher (Phase 2)
│         ├── admin.py
│         ├── apps.py
│         ├── models.py                   ← Order ORM model → MySQL table
│         ├── serializers.py              ← JSON <-> Python + validation
│         ├── views.py                    ← HTTP request handlers
│         ├── urls.py
│         └── tests.py
│
└── consumer/                             ← Standalone Kafka consumer (Phase 2)
      ├── consumer.py
      └── requirements.txt
```

---

## Tech Stack

| Technology | Version | Purpose |
|---|---|---|
| Python | 3.12+ | Programming language |
| Django | 6.x | Web framework, ORM, migrations |
| Django REST Framework | 3.x | REST API toolkit |
| mysqlclient | 2.x | MySQL database driver |
| drf-spectacular | 0.x | OpenAPI 3.0 / Swagger UI |
| MySQL | 8.x | Relational database |
| Apache Kafka | 4.x | Event streaming platform |
| kafka-python | 3.x | Python Kafka client |
| python-decouple | 3.x | Environment variable management |

---

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/your-username/kafka-demo.git
cd kafka-demo
```

### 2. Create and activate a virtual environment

```bash
# Create
python -m venv order_service_env

# Activate — Windows (PowerShell)
order_service_env\Scripts\Activate.ps1

# Activate — macOS / Linux
source order_service_env/bin/activate
```

### 3. Install dependencies

```bash
pip install -r kafka_demo/order_service/requirements.txt
```

### 4. Configure environment variables

```bash
# Copy the template
cp kafka_demo/order_service/.env.example kafka_demo/order_service/.env
```

Open `.env` and fill in your values:

```env
SECRET_KEY=your-secret-key-here
DB_NAME=kafka_demo_db
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_HOST=127.0.0.1
DB_PORT=3306
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC_ORDERS=orders
DEBUG=True
```

> **Note:** `.env` is gitignored — your credentials never leave your machine.

### 5. Run database migrations

```bash
cd kafka_demo/order_service
python manage.py migrate
```

### 6. Start the Django development server

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/api/docs/` to open Swagger UI.

---

## API Endpoints

Base URL: `http://127.0.0.1:8000`

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/orders/` | List all orders (newest first) |
| `POST` | `/api/orders/` | Create a new order + publish Kafka event |
| `GET` | `/api/orders/{id}/` | Retrieve order by ID |
| `PUT` | `/api/orders/{id}/` | Full update (all fields required) |
| `PATCH` | `/api/orders/{id}/` | Partial update |
| `DELETE` | `/api/orders/{id}/` | Delete permanently |

---

## Swagger / API Documentation

| URL | Description |
|---|---|
| `http://127.0.0.1:8000/api/docs/` | **Swagger UI** — Interactive API explorer |
| `http://127.0.0.1:8000/api/redoc/` | ReDoc — Clean read-only documentation |
| `http://127.0.0.1:8000/api/schema/` | Raw OpenAPI 3.0 JSON schema |

---

## Sample API Usage

### Create an Order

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

### Response (HTTP 201 Created)

```json
{
  "id": 1,
  "customer_name": "Alice Johnson",
  "product_name": "Mechanical Keyboard",
  "quantity": 2,
  "amount": "149.99",
  "created_at": "2026-07-11T10:30:00Z"
}
```

> When an order is created, Django automatically publishes an `OrderCreated` event to the Kafka `orders` topic.

---

## Running the Full Kafka Demo (Phase 2)

You need **3 terminal windows** running simultaneously.

### Terminal 1 — Start Kafka Broker

> Kafka 4.x uses KRaft mode — no ZooKeeper needed.

```powershell
# First-time setup only (run once)
cd d:\kafka\kafka_2.13-4.3.1
.\bin\windows\kafka-storage.bat random-uuid
# Copy the UUID output, then:
.\bin\windows\kafka-storage.bat format --config .\config\server.properties --cluster-id <YOUR-UUID> --standalone

# Every time — start the broker
.\bin\windows\kafka-server-start.bat .\config\server.properties
```

Wait for: `[KafkaRaftServer nodeId=1] Kafka Server started`

### Terminal 2 — Start the Consumer

```powershell
cd "d:\kafka demo\kafka_demo"
# Activate venv first
d:\kafka` demo\order_service_env\Scripts\Activate.ps1

python consumer\consumer.py
```

Expected output:
```
==================================================
  Order Service - Kafka Consumer
  Phase 2 - Learning Project
==================================================

[*] Connecting to Kafka at localhost:9092...
[+] Connected to Kafka successfully!
[*] Waiting for orders on topic 'orders'... (Ctrl+C to stop)
```

### Terminal 3 — Start Django

```powershell
cd "d:\kafka demo\kafka_demo\order_service"
d:\kafka` demo\order_service_env\Scripts\Activate.ps1
python manage.py runserver
```

### Create an Order → Watch the Event Flow

Go to `http://127.0.0.1:8000/api/docs/`, use **POST /api/orders/** to create an order.

**Django terminal** logs:
```
POST /api/orders/ HTTP/1.1  201
INFO orders.kafka_producer OrderCreated event published | order_id=1 | topic=orders | partition=0 | offset=0
```

**Consumer terminal** prints:
```
[<] Message received | partition=0 | offset=0

--------------------------------------------------
[OK] OrderCreated Event Received
--------------------------------------------------
  Event Type   : OrderCreated
  Order ID     : 1
  Customer     : Alice Johnson
  Product      : Mechanical Keyboard
  Quantity     : 2
  Amount       : 149.99
  Created At   : 2026-07-11T10:30:00Z
--------------------------------------------------
```

---

## Event Payload

Every time an order is created, Django publishes this event to the `orders` Kafka topic:

```json
{
  "event": "OrderCreated",
  "order_id": 1,
  "customer_name": "Alice Johnson",
  "product_name": "Mechanical Keyboard",
  "quantity": 2,
  "amount": 149.99,
  "created_at": "2026-07-11T10:30:00Z"
}
```

---

## Architecture Overview

### Phase 1 — Synchronous REST API

```
Client
  |
  v
POST /api/orders/
  |
  v
Django (validate + serialize)
  |
  v
MySQL (INSERT order)
  |
  v
HTTP 201 Created
```

### Phase 2 — With Kafka Event Publishing

```
Client
  |
  v
POST /api/orders/
  |
  v
Django (validate + serialize)
  |
  v
MySQL (INSERT order)           <-- order safely stored
  |
  v
Kafka Producer
  |
  v
"orders" topic (Kafka Broker)  <-- event stored
  |
  v
HTTP 201 Created               <-- client gets response immediately
       |
       | (asynchronously, in a separate process)
       v
Consumer reads from "orders" topic
  |
  v
Processes the event (prints / emails / updates inventory / etc.)
```

---

## Project Phases

| Phase | Status | Description |
|---|---|---|
| Phase 1 | ✅ Complete | Django REST Framework + MySQL + Swagger |
| Phase 2 | ✅ Complete | Kafka Producer + Standalone Consumer |
| Phase 3 | 🔜 Upcoming | Consumer Groups + Partitions |
| Phase 4 | 🔜 Upcoming | Retry Logic + Dead Letter Queue |

---

## Troubleshooting

### MySQL

| Error | Fix |
|---|---|
| `Can't connect to MySQL server` | Ensure MySQL is running. Check `DB_HOST` and `DB_PORT` in `.env` |
| `Access denied for user` | Check `DB_USER` and `DB_PASSWORD` in `.env` |
| `Unknown database 'kafka_demo_db'` | Run `CREATE DATABASE kafka_demo_db;` in MySQL shell |
| `No module named 'MySQLdb'` | Activate venv and run `pip install mysqlclient` |

### Kafka

| Error | Fix |
|---|---|
| `[x] ERROR: Cannot connect to Kafka broker` | Start Kafka broker first (Terminal 1) |
| `Failed to publish event` warning in Django | Kafka is not running — order still saved to MySQL |
| Consumer shows no messages | Check topic name matches in `.env` (`KAFKA_TOPIC_ORDERS=orders`) |
| `No module named 'kafka'` | Activate venv and run `pip install kafka-python` |

### Environment

| Error | Fix |
|---|---|
| `No module named 'drf_spectacular'` | Wrong Python — activate the virtual environment first |
| `UndefinedValueError: SECRET_KEY not found` | Copy `.env.example` to `.env` and fill in values |
