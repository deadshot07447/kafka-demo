"""
Orders App Configuration
========================

FILE: orders/apps.py
PURPOSE: Defines metadata and configuration for the 'orders' Django app.
         Django reads this file during startup to understand the app's settings.

COMMUNICATES WITH:
  - settings.py → INSTALLED_APPS lists "orders" which triggers Django to
                  read this AppConfig class
  - models.py   → The ready() hook can be used to connect signals

HOW IT WORKS:
  When Django starts, it reads INSTALLED_APPS in settings.py.
  For each app entry, it looks for an AppConfig class in apps.py.
  The AppConfig provides the app's:
    - name: Python import path (must match the app folder name)
    - default_auto_field: Default primary key type for all models in this app
    - verbose_name: Human-readable name shown in Django Admin

FUTURE KAFKA CHANGES (Phase 2):
  If we use Django signals (a way to run code when models are saved), we'd
  import the signals module in the ready() method:
      def ready(self):
          import orders.signals  # noqa: F401
"""

from django.apps import AppConfig


class OrdersConfig(AppConfig):
    """
    Configuration class for the Orders application.
    """

    # The default primary key type for all models in this app that don't
    # explicitly define a primary key. BigAutoField = 64-bit auto-increment int.
    # This overrides the project-level DEFAULT_AUTO_FIELD in settings.py
    # (they're the same value here, but it's good practice to be explicit).
    default_auto_field = "django.db.models.BigAutoField"

    # The Python dotted path to this app. Must match the folder name exactly.
    # Django uses this to find the app's models, views, urls, etc.
    name = "orders"

    # Human-readable name displayed in Django Admin's sidebar.
    verbose_name = "Order Management"
