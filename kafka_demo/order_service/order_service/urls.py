"""
Project-Level URL Configuration (Root URLconf)
===============================================

FILE: order_service/urls.py
PURPOSE: The MASTER URL router for the entire Django project.
         Every HTTP request enters here first. This file delegates URL handling
         to the appropriate app by "including" their URL configurations.

COMMUNICATES WITH:
  - orders/urls.py   → Included under the "api/" prefix
  - drf_spectacular  → Swagger schema and UI endpoints registered here
  - Django Admin     → Admin UI registered at /admin/

HOW DJANGO URL RESOLUTION WORKS:
  Django reads ROOT_URLCONF = "order_service.urls" from settings.py.
  When a request arrives at /api/orders/, Django:
    1. Reads THIS file (order_service/urls.py)
    2. Tries each pattern in urlpatterns from top to bottom
    3. Finds: path("api/", include("orders.urls"))
    4. Strips "api/" → remaining path: "orders/"
    5. Enters orders/urls.py and matches "orders/" → OrderListCreateView
    6. Calls the view and returns the response

SWAGGER ENDPOINTS:
  /api/schema/  → Raw OpenAPI 3.0 JSON/YAML schema (the machine-readable spec)
  /api/docs/    → Swagger UI (interactive browser-based API explorer)
  /api/redoc/   → ReDoc (alternative documentation viewer — read-only, elegant)

WHY THREE SWAGGER ENDPOINTS?
  - /api/schema/ → For tools that consume the OpenAPI spec (code generators, etc.)
  - /api/docs/   → Swagger UI → Best for TESTING APIs interactively
  - /api/redoc/  → ReDoc     → Best for READING documentation (clean layout)

FUTURE KAFKA CHANGES (Phase 2):
  No changes needed to this file. Kafka producers/consumers run in the background,
  not through HTTP. If we add Kafka admin endpoints later, we'd include them here.
"""

from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    # URL PREFIX: /api/
    # ─────────────────────────────────────────────────────────────────────────
    # include("orders.urls") → delegates to orders/urls.py for all /api/ paths
    # After stripping "api/", orders/urls.py sees "orders/" or "orders/<id>/"
    #
    # WHY THE "api/" PREFIX?
    #   Good API design convention. It:
    #   - Distinguishes API endpoints from HTML pages (/admin/, /health/, etc.)
    #   - Allows versioning later: "api/v1/", "api/v2/"
    #   - Makes it clear to clients that these URLs return JSON
    #
    # namespace="orders" is set inside orders/urls.py via app_name = "orders"
    path("api/", include("orders.urls")),

    # ─────────────────────────────────────────────────────────────────────────
    # OPENAPI SCHEMA (Raw JSON/YAML)
    # URL: /api/schema/
    # ─────────────────────────────────────────────────────────────────────────
    # SpectacularAPIView inspects all registered views, serializers, and URL
    # patterns to generate a complete OpenAPI 3.0 schema document.
    #
    # Accessing /api/schema/ returns the raw JSON schema — the machine-readable
    # contract that describes your entire API.
    # Try: http://127.0.0.1:8000/api/schema/?format=json
    # Or:  http://127.0.0.1:8000/api/schema/?format=yaml
    path(
        "api/schema/",
        SpectacularAPIView.as_view(),
        name="schema",
    ),

    # ─────────────────────────────────────────────────────────────────────────
    # SWAGGER UI (Interactive Documentation)
    # URL: /api/docs/
    # ─────────────────────────────────────────────────────────────────────────
    # SpectacularSwaggerView reads the schema from /api/schema/ and renders it
    # as a full interactive Swagger UI — you can test every endpoint directly
    # from the browser.
    # Access: http://127.0.0.1:8000/api/docs/
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),

    # ─────────────────────────────────────────────────────────────────────────
    # REDOC (Alternative Documentation Viewer)
    # URL: /api/redoc/
    # ─────────────────────────────────────────────────────────────────────────
    # ReDoc is a clean, three-panel documentation viewer — great for sharing
    # readable API documentation with stakeholders.
    # Access: http://127.0.0.1:8000/api/redoc/
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]
