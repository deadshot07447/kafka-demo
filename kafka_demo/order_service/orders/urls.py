"""
Orders App URL Configuration
=============================

FILE: orders/urls.py
PURPOSE: Defines URL patterns specific to the Orders app.
         This file is "included" by the project-level urls.py and handles
         routing for all Order-related API endpoints.

COMMUNICATES WITH:
  - views.py            → URL patterns point to view classes
  - order_service/urls.py → This file is included by the project urls.py

HOW URL ROUTING WORKS IN DJANGO:
  Django matches URLs from top to bottom in the urlpatterns list.
  The FIRST matching pattern wins. The matched URL is then handed to
  the corresponding view for processing.

URL DESIGN (REST conventions):
  /api/orders/         → Collection endpoint (list + create)
  /api/orders/<int:pk>/ → Item endpoint (retrieve + update + delete)

  The <int:pk> is a URL path converter:
    - <int:pk> → matches a sequence of digits and passes it as an integer
                 named 'pk' (primary key) to the view
    - Other converters: <str:name>, <slug:slug>, <uuid:uuid>

WHY .as_view()?
  Our view classes (OrderListCreateView, OrderDetailView) are Python classes.
  Django's URL system expects a CALLABLE (a function).
  .as_view() converts the class into a callable function that Django can invoke.

APP_NAME (Namespacing):
  app_name = "orders" allows you to use named URL patterns in templates or
  reverse() calls: reverse("orders:order-list")
  This prevents URL name conflicts when multiple apps have similar URL names.

FUTURE KAFKA CHANGES (Phase 2):
  No changes needed to this file. URL routing is independent of Kafka.
"""

from django.urls import path

from . import views

# Namespace for this app's URLs.
# Used with reverse("orders:order-list") and in tests.
app_name = "orders"

urlpatterns = [
    # ─────────────────────────────────────────────────────────────────────────
    # ENDPOINT 1: Order Collection
    # URL: /api/orders/
    # ─────────────────────────────────────────────────────────────────────────
    # This URL handles TWO methods:
    #   GET  /api/orders/  → List all orders (OrderListCreateView.list)
    #   POST /api/orders/  → Create a new order (OrderListCreateView.create)
    #
    # .as_view() converts the class-based view into a callable Django can use.
    # DRF's generic view dispatches to .list() for GET and .create() for POST.
    path(
        "orders/",                          # URL pattern (relative to /api/ prefix)
        views.OrderListCreateView.as_view(), # View class converted to callable
        name="order-list",                  # Named URL for reverse() lookups
    ),

    # ─────────────────────────────────────────────────────────────────────────
    # ENDPOINT 2: Order Item
    # URL: /api/orders/<int:pk>/
    # ─────────────────────────────────────────────────────────────────────────
    # <int:pk> is a URL path converter that:
    #   - Matches only integer values (e.g., 1, 42, 1000)
    #   - Rejects non-integers (e.g., /api/orders/abc/ → 404)
    #   - Passes the integer to the view as keyword argument 'pk'
    #   - The view uses 'pk' to look up the specific Order record
    #
    # This URL handles FOUR methods:
    #   GET    /api/orders/{id}/ → Retrieve one order (OrderDetailView.retrieve)
    #   PUT    /api/orders/{id}/ → Full update (OrderDetailView.update)
    #   PATCH  /api/orders/{id}/ → Partial update (OrderDetailView.partial_update)
    #   DELETE /api/orders/{id}/ → Delete (OrderDetailView.destroy)
    path(
        "orders/<int:pk>/",                # <int:pk> captures the order ID from URL
        views.OrderDetailView.as_view(),   # View class converted to callable
        name="order-detail",               # Named URL for reverse() lookups
    ),
]
