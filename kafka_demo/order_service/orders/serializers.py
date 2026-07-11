"""
Order Serializer
================

FILE: orders/serializers.py
PURPOSE: Acts as the bridge between the Django ORM model (Python objects) and
         the HTTP layer (JSON). It handles three responsibilities:
           1. SERIALIZATION   → Python/Django model instance → JSON dict (for responses)
           2. DESERIALIZATION → Incoming JSON → Python dict → validated data → model save
           3. VALIDATION      → Ensures incoming data is correct before touching the database

COMMUNICATES WITH:
  - models.py → ModelSerializer reads the Order model to auto-generate fields
  - views.py  → Views instantiate this serializer to process requests/responses
  - drf-spectacular → Inspects this serializer to generate the OpenAPI schema for Swagger

WHY SERIALIZERS EXIST:
  HTTP speaks JSON (text). Django ORM speaks Python objects. Serializers are the
  translators. They also act as the security/validation layer — raw user input
  NEVER goes directly into the database. It always passes through a serializer first.

WHAT IS A ModelSerializer?
  A ModelSerializer is a DRF shortcut that automatically generates serializer
  fields by reading the corresponding Django model. Without ModelSerializer you
  would need to manually define every field like this:
      customer_name = serializers.CharField(max_length=255)
      amount = serializers.DecimalField(max_digits=10, decimal_places=2)
      ... (for every single field)
  ModelSerializer does all of this automatically.

FUTURE KAFKA CHANGES (Phase 2):
  This file will NOT need changes. Serializers are HTTP/data layer concerns.
  Kafka events will be published in views.py AFTER serializer.save() succeeds.
"""

from rest_framework import serializers

from .models import Order


class OrderSerializer(serializers.ModelSerializer):
    """
    Serializer for the Order model.

    This class handles the full lifecycle of Order data:
    - Defines which fields are exposed via the API
    - Validates incoming request data before saving
    - Converts model instances to JSON-serializable dicts
    - Provides rich metadata for Swagger/OpenAPI documentation

    HOW ModelSerializer WORKS:
      DRF reads the Order model's field definitions and automatically maps them:
        BigAutoField    → IntegerField (read-only)
        CharField       → CharField
        PositiveIntegerField → IntegerField (with min_value=0 validator)
        DecimalField    → DecimalField
        DateTimeField   → DateTimeField (read-only because auto_now_add=True)
    """

    class Meta:
        """
        The Meta class configures the serializer's behavior.
        Think of it as "settings" for the serializer.
        """

        # The Django model this serializer is based on.
        # DRF reads this model to auto-generate field definitions.
        model = Order

        # '__all__' exposes all model fields in the API.
        # Alternatively, list specific fields: fields = ['id', 'customer_name', ...]
        # You can exclude fields using: exclude = ['some_internal_field']
        #
        # For this project, we expose all fields — nothing needs to be hidden.
        fields = "__all__"

        # READ-ONLY FIELDS:
        # These fields are included in API responses but CANNOT be set by the client.
        # The client cannot send 'id' or 'created_at' in a POST/PUT request body.
        #
        # Why read_only for 'id'?
        #   The database auto-generates 'id'. The client should never set it.
        #   If a client sends {"id": 999, "customer_name": "Alice"}, DRF ignores the 'id'.
        #
        # Why read_only for 'created_at'?
        #   auto_now_add=True in the model means Django sets this automatically.
        #   The client should never override the creation timestamp.
        read_only_fields = ("id", "created_at")

        # EXTRA KWARGS:
        # Provides additional per-field configuration without overriding the
        # entire field. These kwargs are merged into the auto-generated field.
        #
        # We use this to add:
        #   - help_text: Descriptions that appear in the Swagger UI schema
        #   - label: Human-readable field name in Swagger UI
        #   - example: Sample values shown in Swagger's "Try it out" feature
        #
        # These do NOT affect API behavior — they are purely for documentation.
        extra_kwargs = {
            "id": {
                "label": "Order ID",
                "read_only": True,
                "help_text": "Auto-generated unique identifier for this order.",
            },
            "customer_name": {
                "label": "Customer Name",
                "help_text": "Full name of the customer placing the order. Max 255 characters.",
                "style": {"placeholder": "e.g., Alice Johnson"},
            },
            "product_name": {
                "label": "Product Name",
                "help_text": "Name of the product being ordered. Max 255 characters.",
                "style": {"placeholder": "e.g., Mechanical Keyboard"},
            },
            "quantity": {
                "label": "Quantity",
                "help_text": "Number of units ordered. Must be a positive integer (>= 1).",
                "min_value": 1,  # Extra validation: quantity must be at least 1
            },
            "amount": {
                "label": "Order Amount",
                "help_text": (
                    "Total order amount. "
                    "Supports up to 10 digits with 2 decimal places (e.g., 12999.99)."
                ),
            },
            "created_at": {
                "label": "Created At",
                "read_only": True,
                "help_text": "Timestamp (UTC) when this order was created. Set automatically.",
            },
        }

    # ─────────────────────────────────────────────────────────────────────────
    # CUSTOM VALIDATION METHOD: validate_quantity
    # ─────────────────────────────────────────────────────────────────────────
    # DRF supports field-level validation via methods named: validate_<field_name>
    # These run AFTER the field's built-in validation (type checking, min/max).
    #
    # Why add this when we already have min_value=1 in extra_kwargs?
    #   To provide a more descriptive error message than the generic DRF message.
    #   This teaches you the pattern for writing custom validation logic.
    #
    # HOW VALIDATION WORKS:
    #   1. DRF calls field-type validators (e.g., PositiveIntegerField checks >= 0)
    #   2. DRF calls extra_kwargs validators (min_value=1)
    #   3. DRF calls validate_<field_name> methods (this method)
    #   4. DRF calls validate(self, data) for cross-field validation
    #   If ANY step raises serializers.ValidationError, the request is rejected
    #   with HTTP 400 Bad Request and the error message is returned in the response.
    def validate_quantity(self, value: int) -> int:
        """
        Field-level validator for the quantity field.
        Ensures the quantity is at least 1.

        Args:
            value: The deserialized integer value from the request.

        Returns:
            The validated value (passed through if valid).

        Raises:
            serializers.ValidationError: If quantity is less than 1.
        """
        if value < 1:
            raise serializers.ValidationError(
                "Quantity must be at least 1. You cannot order zero or negative items."
            )
        return value

    # ─────────────────────────────────────────────────────────────────────────
    # CUSTOM VALIDATION METHOD: validate_amount
    # ─────────────────────────────────────────────────────────────────────────
    def validate_amount(self, value):
        """
        Field-level validator for the amount field.
        Ensures the order amount is positive.

        Args:
            value: The deserialized Decimal value from the request.

        Returns:
            The validated value.

        Raises:
            serializers.ValidationError: If amount is zero or negative.
        """
        if value <= 0:
            raise serializers.ValidationError(
                "Order amount must be greater than zero."
            )
        return value

    # ─────────────────────────────────────────────────────────────────────────
    # CROSS-FIELD VALIDATION: validate()
    # ─────────────────────────────────────────────────────────────────────────
    # The validate() method runs AFTER all individual field validators pass.
    # Use it when a validation rule involves more than one field together.
    #
    # Example: Validate that the total amount makes sense given the quantity.
    # If quantity=1000 but amount=0.01, something is suspicious.
    # For now we add a basic sanity check.
    def validate(self, attrs: dict) -> dict:
        """
        Object-level (cross-field) validator.
        Runs after all individual field validators pass.

        Args:
            attrs: Dictionary of all validated field values.

        Returns:
            The validated attrs dictionary.

        Raises:
            serializers.ValidationError: If cross-field logic fails.
        """
        quantity = attrs.get("quantity", 1)
        amount = attrs.get("amount", 0)

        # Sanity check: average unit price should be at least $0.01
        # This guards against clearly erroneous data (e.g., 1000 items for $0.01 total)
        if quantity > 0 and amount > 0:
            unit_price = amount / quantity
            if unit_price < 0.01:
                raise serializers.ValidationError(
                    "The per-unit price (amount / quantity) is suspiciously low. "
                    "Please verify the order amount and quantity."
                )

        return attrs
