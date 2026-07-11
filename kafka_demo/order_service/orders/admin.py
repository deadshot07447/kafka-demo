"""
Order Admin Configuration
=========================

FILE: orders/admin.py
PURPOSE: Registers the Order model with Django's built-in Admin interface.
         Once registered, Django automatically generates a full CRUD web UI
         for Orders at http://127.0.0.1:8000/admin/orders/order/

COMMUNICATES WITH:
  - models.py → Imports the Order model to register it
  - Django Admin framework → Reads this file to build the admin UI

WHY THIS FILE EXISTS:
  Django Admin is a powerful, auto-generated management interface. Without
  registering your model here, the admin panel has no knowledge of your model
  and won't show it in the interface.

FUTURE KAFKA CHANGES (Phase 2):
  No changes needed. Admin is a developer/ops tool independent of Kafka.

HOW TO ACCESS ADMIN:
  1. Run: python manage.py createsuperuser
  2. Start the server: python manage.py runserver
  3. Visit: http://127.0.0.1:8000/admin/
  4. Login with the superuser credentials you created
"""

from django.contrib import admin

from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """
    Customizes how Orders appear in the Django Admin interface.

    @admin.register(Order) is a decorator that registers the Order model with
    Django Admin, using OrderAdmin as the configuration class.

    This is equivalent to writing:
        admin.site.register(Order, OrderAdmin)
    The decorator syntax is cleaner and more Pythonic.
    """

    # ─────────────────────────────────────────────────────────────────────────
    # LIST DISPLAY
    # ─────────────────────────────────────────────────────────────────────────
    # Controls which columns appear in the Orders list view (table view).
    # Without this, Admin only shows the __str__ representation of each Order.
    # With this, you get a proper table with sortable columns.
    list_display = (
        "id",
        "customer_name",
        "product_name",
        "quantity",
        "amount",
        "created_at",
    )

    # ─────────────────────────────────────────────────────────────────────────
    # LIST FILTER
    # ─────────────────────────────────────────────────────────────────────────
    # Adds a sidebar filter panel in the list view.
    # Allows filtering orders by creation date with options like:
    # "Today", "Past 7 days", "This month", "This year"
    list_filter = ("created_at",)

    # ─────────────────────────────────────────────────────────────────────────
    # SEARCH FIELDS
    # ─────────────────────────────────────────────────────────────────────────
    # Adds a search bar at the top of the list view.
    # Django performs a case-insensitive LIKE query on these fields.
    # Example: searching "Alice" runs:
    #   WHERE customer_name LIKE '%Alice%' OR product_name LIKE '%Alice%'
    search_fields = ("customer_name", "product_name")

    # ─────────────────────────────────────────────────────────────────────────
    # READ-ONLY FIELDS
    # ─────────────────────────────────────────────────────────────────────────
    # Fields that should be displayed but not editable in the detail/edit view.
    # id and created_at are auto-set by the database — they should never be
    # manually edited.
    readonly_fields = ("id", "created_at")

    # ─────────────────────────────────────────────────────────────────────────
    # ORDERING
    # ─────────────────────────────────────────────────────────────────────────
    # Default sort order in the Admin list view.
    # "-created_at" means newest orders appear first.
    # This overrides the model's Meta.ordering for the Admin view.
    ordering = ("-created_at",)
