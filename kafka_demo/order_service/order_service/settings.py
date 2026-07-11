"""
Django Settings for the Order Service Project
==============================================

This file is the central configuration hub for the entire Django project.
Every time Django starts, it reads this file to understand:
  - Which apps are installed
  - How to connect to the database
  - How to handle security
  - What middleware to apply
  - How REST Framework should behave
  - How Swagger documentation should be generated

Think of settings.py as the "blueprint" that Django reads before doing anything.

HOW IT IS USED:
  manage.py automatically points to this file via the environment variable:
  DJANGO_SETTINGS_MODULE = "order_service.settings"

FUTURE KAFKA CHANGES:
  When Kafka is added in Phase 2, we will add:
  - KAFKA_BOOTSTRAP_SERVERS = "localhost:9092"
  - KAFKA_TOPIC_ORDERS = "orders"
  These will sit alongside the existing settings without changing anything here.
"""

from pathlib import Path

from decouple import config

# ─────────────────────────────────────────────────────────────────────────────
# BASE DIRECTORY
# ─────────────────────────────────────────────────────────────────────────────
# Path(__file__) → the absolute path to THIS file (settings.py)
# .resolve().parent.parent → go up two levels to reach the project root
# This is used to build absolute paths to other files (e.g., the database file
# if using SQLite). For MySQL, we do not use BASE_DIR for the DB path, but it
# is still useful for STATIC_ROOT, MEDIA_ROOT, and TEMPLATES.
BASE_DIR = Path(__file__).resolve().parent.parent


# ─────────────────────────────────────────────────────────────────────────────
# SECURITY SETTINGS
# ─────────────────────────────────────────────────────────────────────────────

# SECRET_KEY is used by Django for cryptographic signing (sessions, CSRF tokens,
# password reset links, etc.). It is loaded from the .env file via python-decouple.
# NEVER hardcode this value or commit it to version control.
SECRET_KEY = config("SECRET_KEY")

# DEBUG is loaded from .env. Defaults to False for safety if not set.
# Set DEBUG=True in .env for local development.
# NEVER set DEBUG=True in production — it exposes full tracebacks to users.
DEBUG = config("DEBUG", default=False, cast=bool)

# ALLOWED_HOSTS controls which hostnames Django will accept requests from.
# During development with DEBUG=True, an empty list is fine.
# In production you would set this to your actual domain: ["api.yoursite.com"]
ALLOWED_HOSTS = []


# ─────────────────────────────────────────────────────────────────────────────
# INSTALLED APPS
# ─────────────────────────────────────────────────────────────────────────────
# Django uses this list to know which apps exist in the project.
# Apps MUST be listed here for:
#   - Their models to be recognized (and migrated to the database)
#   - Their admin classes to be available
#   - Their static files to be collected
#
# Beginner mistake: Forgetting to add your own app here. If you create a model
# in the `orders` app but forget to list `orders` in INSTALLED_APPS, Django
# will never know that app or its models exist.
INSTALLED_APPS = [
    # ── Django's built-in apps ──────────────────────────────────────────────
    "django.contrib.admin",        # The Django admin panel (/admin/)
    "django.contrib.auth",         # User authentication system
    "django.contrib.contenttypes", # Framework for generic relationships
    "django.contrib.sessions",     # Session management
    "django.contrib.messages",     # Flash messaging framework
    "django.contrib.staticfiles",  # Static file handling (CSS, JS, images)

    # ── Third-party apps ────────────────────────────────────────────────────
    "rest_framework",              # Django REST Framework - the API toolkit
    "drf_spectacular",             # OpenAPI 3.0 schema generation + Swagger UI

    # ── Our app ─────────────────────────────────────────────────────────────
    "orders",                      # The Order Service app we built
]


# ─────────────────────────────────────────────────────────────────────────────
# MIDDLEWARE
# ─────────────────────────────────────────────────────────────────────────────
# Middleware are functions that sit BETWEEN the web server and Django views.
# Every HTTP request passes through all middleware IN ORDER (top to bottom).
# Every HTTP response passes through all middleware IN REVERSE ORDER.
# Think of middleware as a pipeline of filters/processors.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",          # Adds security headers
    "django.contrib.sessions.middleware.SessionMiddleware",   # Manages user sessions
    "django.middleware.common.CommonMiddleware",              # URL normalization
    "django.middleware.csrf.CsrfViewMiddleware",             # CSRF protection
    "django.contrib.auth.middleware.AuthenticationMiddleware",# Attaches user to request
    "django.contrib.messages.middleware.MessageMiddleware",   # Flash messages
    "django.middleware.clickjacking.XFrameOptionsMiddleware", # Clickjacking protection
]


# ─────────────────────────────────────────────────────────────────────────────
# URL CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────
# This tells Django where to find the ROOT URL configuration.
# Django reads order_service/urls.py first when routing any incoming request.
ROOT_URLCONF = "order_service.urls"


# ─────────────────────────────────────────────────────────────────────────────
# TEMPLATES
# ─────────────────────────────────────────────────────────────────────────────
# Templates are HTML files with Django template language. We use the default
# Django template engine. DRF's browsable API and Django Admin use templates.
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# ─────────────────────────────────────────────────────────────────────────────
# WSGI APPLICATION
# ─────────────────────────────────────────────────────────────────────────────
# WSGI (Web Server Gateway Interface) is the standard interface between Python
# web apps and web servers (Nginx, Apache, Gunicorn). When running in
# production with Gunicorn, it uses this entry point.
WSGI_APPLICATION = "order_service.wsgi.application"


# ─────────────────────────────────────────────────────────────────────────────
# DATABASE CONFIGURATION (MySQL)
# ─────────────────────────────────────────────────────────────────────────────
# This section tells Django how to connect to MySQL.
#
# HOW DJANGO ORM COMMUNICATES WITH MYSQL:
#   1. You write Python: Order.objects.all()
#   2. Django ORM translates this to SQL: SELECT * FROM orders_order;
#   3. mysqlclient opens a TCP connection to MySQL at HOST:PORT
#   4. Authenticates with USER and PASSWORD
#   5. Executes the SQL on the NAME database
#   6. Returns results as Python objects (Order instances)
#
# ENGINE OPTIONS:
#   "django.db.backends.mysql"      → MySQL (what we use)
#   "django.db.backends.sqlite3"    → SQLite (default for learning projects)
#   "django.db.backends.postgresql" → PostgreSQL
#
# ⚠️  Credentials are loaded from the .env file via python-decouple.
#     Never hardcode credentials here. The .env file is gitignored.
DATABASES = {
    "default": {
        # The database backend. This tells Django to use MySQL via mysqlclient.
        "ENGINE": "django.db.backends.mysql",

        # All values read from .env — change them there, not here.
        "NAME": config("DB_NAME", default="kafka_demo_db"),
        "USER": config("DB_USER"),
        "PASSWORD": config("DB_PASSWORD"),
        "HOST": config("DB_HOST", default="127.0.0.1"),
        "PORT": config("DB_PORT", default="3306"),

        # charset=utf8mb4 supports full Unicode including emojis.
        "OPTIONS": {
            "charset": "utf8mb4",
        },
    }
}


# ─────────────────────────────────────────────────────────────────────────────
# PASSWORD VALIDATION
# ─────────────────────────────────────────────────────────────────────────────
# These validators apply when creating/changing user passwords via Django's auth
# system (e.g., when creating a superuser via manage.py createsuperuser).
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# ─────────────────────────────────────────────────────────────────────────────
# INTERNATIONALIZATION
# ─────────────────────────────────────────────────────────────────────────────
LANGUAGE_CODE = "en-us"

# TIME_ZONE: All datetime objects stored by Django are stored in UTC.
# Django converts to the local timezone only when displaying to users.
# Using UTC in the database is a best practice — it prevents timezone confusion
# especially when your server and users are in different timezones.
TIME_ZONE = "UTC"

USE_I18N = True    # Enable Django's translation framework
USE_TZ = True      # Store datetimes as timezone-aware (UTC) in the database


# ─────────────────────────────────────────────────────────────────────────────
# STATIC FILES
# ─────────────────────────────────────────────────────────────────────────────
# Static files are CSS, JavaScript, and images served by the web server.
# During development, Django serves static files automatically.
# The Swagger UI (drf-spectacular) needs Django's static file support
# to serve its CSS and JavaScript.
STATIC_URL = "static/"


# ─────────────────────────────────────────────────────────────────────────────
# DEFAULT PRIMARY KEY
# ─────────────────────────────────────────────────────────────────────────────
# Defines the default type for auto-generated primary key fields in models.
# BigAutoField = 64-bit integer (supports up to 9.2 quintillion rows).
# This is better than AutoField (32-bit, supports ~2.1 billion rows).
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ─────────────────────────────────────────────────────────────────────────────
# DJANGO REST FRAMEWORK CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────
# This dict configures global DRF behavior.
# Every DRF view in the project inherits these defaults.
#
# DEFAULT_RENDERER_CLASSES:
#   JSONRenderer       → returns clean JSON (used by API clients, Postman, curl)
#   BrowsableAPIRenderer → returns a styled HTML page (used in the browser)
#   In development, BrowsableAPIRenderer is great for exploration.
#   In production, you'd remove it and only use JSONRenderer.
#
# DEFAULT_PARSER_CLASSES:
#   JSONParser        → parses incoming JSON request bodies
#   FormParser        → parses HTML form submissions
#   MultiPartParser   → parses file uploads
#
# DEFAULT_SCHEMA_CLASS:
#   drf_spectacular is set as the schema generator.
#   This is what hooks drf-spectacular into DRF so it can inspect all
#   your views and serializers to auto-generate the OpenAPI schema.
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",          # For API clients (JSON)
        "rest_framework.renderers.BrowsableAPIRenderer",  # For browser exploration
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",       # Parse JSON request bodies
        "rest_framework.parsers.FormParser",       # Parse HTML form data
        "rest_framework.parsers.MultiPartParser",  # Parse file uploads
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",  # Swagger integration
}


# ─────────────────────────────────────────────────────────────────────────────
# DRF-SPECTACULAR (SWAGGER / OPENAPI) CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────
# These settings control the metadata that appears at the top of your
# Swagger UI documentation page.
#
# WHAT IS OPENAPI?
#   OpenAPI (formerly Swagger) is a standard specification for describing REST APIs.
#   It is a JSON/YAML document that describes:
#     - All endpoints (paths)
#     - Request/response formats
#     - Authentication schemes
#     - Data models (schemas)
#
# WHAT IS SWAGGER UI?
#   Swagger UI is a browser-based interface that reads an OpenAPI specification
#   and renders it as an interactive API explorer — you can call your APIs
#   directly from the browser without writing any code.
#
# WHY DRF-SPECTACULAR?
#   drf-spectacular is the OFFICIALLY RECOMMENDED package by the Django REST
#   Framework team. It inspects your serializers, views, and URL patterns
#   and automatically generates a complete OpenAPI 3.0 specification.
#   This means your documentation is ALWAYS in sync with your code.
SPECTACULAR_SETTINGS = {
    # Displayed as the title in Swagger UI
    "TITLE": "Order Service API",

    # Displayed as the subtitle/description in Swagger UI
    "DESCRIPTION": (
        "A RESTful Order Management API built with Django REST Framework and MySQL. "
        "This API supports creating, retrieving, updating, and deleting orders. "
        "Phase 1 of the Kafka Learning Project."
    ),

    # API version — displayed in Swagger UI
    "VERSION": "1.0.0",

    # If True, each endpoint shows the HTTP method and URL together in the sidebar
    "SERVE_INCLUDE_SCHEMA": False,

    # Enables the Swagger UI endpoint to serve itself as a schema
    "SWAGGER_UI_SETTINGS": {
        "deepLinking": True,         # Makes URLs linkable to specific endpoints
        "displayRequestDuration": True,  # Shows how long each request takes
        "filter": True,              # Adds a search/filter bar to Swagger UI
    },

    # COMPONENT_SPLIT_REQUEST: When True, separate schemas are generated for
    # request bodies vs. response bodies. Useful when read/write fields differ
    # (e.g., 'id' and 'created_at' are read-only).
    "COMPONENT_SPLIT_REQUEST": True,
}


# ─────────────────────────────────────────────────────────────────────────────
# KAFKA CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────
# These settings control how Django connects to the Kafka broker.
# They are read by orders/kafka_producer.py at runtime.
# Both values are loaded from .env via python-decouple.
KAFKA_BOOTSTRAP_SERVERS = config("KAFKA_BOOTSTRAP_SERVERS", default="localhost:9092")
KAFKA_TOPIC_ORDERS = config("KAFKA_TOPIC_ORDERS", default="orders")

