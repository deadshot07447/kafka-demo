"""
Order Views
===========

FILE: orders/views.py
PURPOSE: Handles all incoming HTTP requests for the Order resource.
         Views receive an HTTP request, use the serializer to validate/transform
         data, interact with the database via the ORM, and return an HTTP response.

COMMUNICATES WITH:
  - serializers.py      → Every view uses OrderSerializer
  - models.py           → Views query/modify Order objects via Django ORM
  - urls.py             → URL patterns route requests to these views
  - kafka_producer.py   → OrderListCreateView calls publish_order_created_event()
                          after a new order is saved to MySQL

WHAT ARE DRF GENERIC VIEWS?
  DRF ships with pre-built "generic" views that implement common patterns:
  - ListCreateAPIView           → GET (list) + POST (create)
  - RetrieveUpdateDestroyAPIView → GET (single) + PUT + PATCH + DELETE

  We use these instead of writing everything from scratch. The generic views
  handle all the boilerplate: calling the serializer, validating, saving,
  returning the right HTTP status codes. We only need to specify WHAT model
  and WHAT serializer to use.

HOW GENERIC VIEWS WORK INTERNALLY:
  ListCreateAPIView inherits from:
    CreateModelMixin → provides .create() which handles POST
    ListModelMixin   → provides .list() which handles GET
    GenericAPIView   → provides .get_queryset() and .get_serializer()

  RetrieveUpdateDestroyAPIView inherits from:
    RetrieveModelMixin → provides .retrieve() which handles GET
    UpdateModelMixin   → provides .update() and .partial_update() for PUT/PATCH
    DestroyModelMixin  → provides .destroy() which handles DELETE
    GenericAPIView     → base class

KAFKA CHANGES (Phase 2 — IMPLEMENTED):
  OrderListCreateView.create() is overridden to publish an OrderCreated event
  to Kafka AFTER the order is successfully saved to MySQL.

  The flow is:
    1. Validate request data (serializer.is_valid)
    2. Save order to MySQL (serializer.save → INSERT SQL)
    3. Prepare HTTP 201 response
    4. Publish OrderCreated event to Kafka (fire-and-forget style)
    5. Return the HTTP 201 response

  If Kafka is unavailable, step 4 logs a warning and step 5 still executes.
  The API NEVER returns an error just because Kafka is down.

ENDPOINT REFERENCE:
  OrderListCreateView          → GET /api/orders/       (list all orders)
                               → POST /api/orders/      (create new order)
  OrderDetailView              → GET /api/orders/{id}/  (retrieve one order)
                               → PUT /api/orders/{id}/  (full update)
                               → PATCH /api/orders/{id}/(partial update)
                               → DELETE /api/orders/{id}/ (delete)
"""

from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import generics, status
from rest_framework.response import Response

from .kafka_producer import publish_order_created_event  # Phase 2: Kafka integration
from .models import Order
from .serializers import OrderSerializer


# ─────────────────────────────────────────────────────────────────────────────
# SAMPLE DATA FOR SWAGGER DOCUMENTATION
# ─────────────────────────────────────────────────────────────────────────────
# These example objects appear in the Swagger UI "Try it out" section.
# They help API consumers understand the expected request/response format.

# Example: a valid request body for creating an order
_order_request_example = OpenApiExample(
    name="Create Order Example",
    summary="A valid order creation request",
    description="Provide customer name, product name, quantity, and amount.",
    value={
        "customer_name": "Alice Johnson",
        "product_name": "Mechanical Keyboard",
        "quantity": 2,
        "amount": "149.99",
    },
    request_only=True,  # This example only shows in the request body section
)

# Example: what the server returns after creating/fetching an order
_order_response_example = OpenApiExample(
    name="Order Response Example",
    summary="A complete order object returned by the API",
    value={
        "id": 1,
        "customer_name": "Alice Johnson",
        "product_name": "Mechanical Keyboard",
        "quantity": 2,
        "amount": "149.99",
        "created_at": "2024-01-15T10:30:00Z",
    },
    response_only=True,  # This example only shows in the response section
)

# Example: validation error response
_validation_error_example = OpenApiExample(
    name="Validation Error Example",
    summary="Response when request data fails validation",
    value={
        "customer_name": ["This field is required."],
        "quantity": ["Quantity must be at least 1."],
    },
    response_only=True,
)


# ─────────────────────────────────────────────────────────────────────────────
# VIEW 1: Order List + Create
# ─────────────────────────────────────────────────────────────────────────────

@extend_schema_view(
    # ── Swagger documentation for GET /api/orders/ ───────────────────────────
    list=extend_schema(
        summary="List All Orders",
        description=(
            "Retrieve a list of all orders in the system, sorted by creation date "
            "(newest first). Returns an empty list if no orders exist."
        ),
        responses={
            200: OpenApiResponse(
                response=OrderSerializer(many=True),
                description="Successfully retrieved the list of orders.",
                examples=[_order_response_example],
            ),
        },
        tags=["Orders"],
    ),
    # ── Swagger documentation for POST /api/orders/ ──────────────────────────
    create=extend_schema(
        summary="Create a New Order",
        description=(
            "Create a new order by providing customer name, product name, "
            "quantity, and amount. The id and created_at fields are auto-generated. "
            "Quantity must be >= 1 and amount must be > 0."
        ),
        request=OrderSerializer,
        responses={
            201: OpenApiResponse(
                response=OrderSerializer,
                description="Order created successfully.",
                examples=[_order_response_example],
            ),
            400: OpenApiResponse(
                description="Bad Request — validation error in the submitted data.",
                examples=[_validation_error_example],
            ),
        },
        examples=[_order_request_example],
        tags=["Orders"],
    ),
)
class OrderListCreateView(generics.ListCreateAPIView):
    """
    Handles two endpoints on the /api/orders/ URL:
      GET  /api/orders/  → Returns a list of all orders
      POST /api/orders/  → Creates a new order

    HOW ListCreateAPIView HANDLES EACH METHOD:

    GET (list):
      1. Calls get_queryset() → returns Order.objects.all() (ordered by -created_at)
      2. Calls OrderSerializer(queryset, many=True) → serializes all orders to JSON
      3. Returns HTTP 200 OK with the JSON list

    POST (create):
      1. Calls OrderSerializer(data=request.data) with incoming JSON
      2. Calls serializer.is_valid(raise_exception=True) → validates all fields
         → On failure: DRF automatically returns HTTP 400 with error details
      3. Calls serializer.save() → calls Order.objects.create(**validated_data)
         → Django ORM runs: INSERT INTO orders_order (...) VALUES (...)
      4. Returns HTTP 201 Created with the serialized new order

    WHY WE DON'T WRITE get()/post() METHODS:
      ListCreateAPIView inherits them from ListModelMixin and CreateModelMixin.
      We only need to provide queryset and serializer_class — the rest is handled.
    """

    # queryset: The base set of objects this view operates on.
    # Order.objects.all() fetches ALL orders from the database.
    # The model's Meta.ordering = ["-created_at"] applies automatically.
    # 
    # IMPORTANT: Always assign a queryset attribute, not the result of a query.
    # Do NOT write: queryset = Order.objects.all()  <-- this is evaluated once
    # The generic view calls get_queryset() at each request, which uses this.
    queryset = Order.objects.all()

    # serializer_class: Tells the view which serializer to use for both
    # serializing responses (Python → JSON) and deserializing requests (JSON → Python).
    serializer_class = OrderSerializer

    def create(self, request, *args, **kwargs):
        """
        Overrides DRF's default create() to add Kafka event publishing.

        WHY OVERRIDE create() INSTEAD OF perform_create()?
          DRF generic views have two hooks for creation:
            - perform_create(serializer): Called to save the object. Override to
              add logic around the database save itself (e.g., set owner field).
            - create(request, ...): Called to handle the full POST request lifecycle.
              Override when you need access to the final Response object.

          We override create() because we want to publish the event AFTER the
          response is prepared — so we have response.data (the serialized order
          including the database-assigned 'id' and 'created_at') ready to put
          into the Kafka event payload.

        THE FLOW:
          1. super().create() calls:
               a. get_serializer(data=request.data)
               b. serializer.is_valid(raise_exception=True)  ← validates input
               c. perform_create(serializer)                 ← saves to MySQL
               d. returns Response(serializer.data, status=201)
          2. We capture that response
          3. We call publish_order_created_event(response.data)
               → Publishes the OrderCreated event to Kafka
               → If Kafka is down, logs a warning, continues
          4. We return the response

        WHY PUBLISH AFTER SAVE (NOT BEFORE)?
          Before saving, we don't have the order's 'id' or 'created_at' — these
          are assigned by MySQL. The event payload needs the order ID so consumers
          know which order was created. Always publish AFTER a successful save.

        WHY DOESN'T A KAFKA FAILURE AFFECT THE HTTP RESPONSE?
          publish_order_created_event() catches all Kafka errors internally and
          logs them as warnings. It never raises an exception to this method.
          The order is already in MySQL — the event publishing is best-effort.
        """
        # Step 1: Let DRF handle the full create lifecycle (validate → save → 201)
        # super() refers to ListCreateAPIView's create() method
        response = super().create(request, *args, **kwargs)

        # Step 2: Publish OrderCreated event to Kafka
        # response.data is an OrderedDict with all serialized order fields:
        # {'id': 1, 'customer_name': 'Alice', 'product_name': 'Laptop', ...}
        # We pass it as a plain dict using dict() for safety
        publish_order_created_event(dict(response.data))

        # Step 3: Return the HTTP 201 Created response (same as before Kafka)
        # The client receives exactly the same response regardless of Kafka status
        return response


# ─────────────────────────────────────────────────────────────────────────────
# VIEW 2: Order Detail (Retrieve, Update, Delete a single order by ID)
# ─────────────────────────────────────────────────────────────────────────────

@extend_schema_view(
    # ── Swagger documentation for GET /api/orders/{id}/ ─────────────────────
    retrieve=extend_schema(
        summary="Retrieve an Order by ID",
        description=(
            "Fetch the details of a single order using its unique ID. "
            "Returns HTTP 404 if no order with the given ID exists."
        ),
        responses={
            200: OpenApiResponse(
                response=OrderSerializer,
                description="Order found and returned successfully.",
                examples=[_order_response_example],
            ),
            404: OpenApiResponse(description="Order not found."),
        },
        tags=["Orders"],
    ),
    # ── Swagger documentation for PUT /api/orders/{id}/ ─────────────────────
    update=extend_schema(
        summary="Full Update of an Order",
        description=(
            "Replace ALL fields of an existing order. Every required field "
            "(customer_name, product_name, quantity, amount) MUST be provided. "
            "Omitting any field will cause a validation error. "
            "Use PATCH for partial updates."
        ),
        request=OrderSerializer,
        responses={
            200: OpenApiResponse(
                response=OrderSerializer,
                description="Order updated successfully.",
                examples=[_order_response_example],
            ),
            400: OpenApiResponse(
                description="Validation error.",
                examples=[_validation_error_example],
            ),
            404: OpenApiResponse(description="Order not found."),
        },
        examples=[_order_request_example],
        tags=["Orders"],
    ),
    # ── Swagger documentation for PATCH /api/orders/{id}/ ───────────────────
    partial_update=extend_schema(
        summary="Partial Update of an Order",
        description=(
            "Update one or more fields of an existing order without requiring all "
            "fields. Only the fields you provide will be updated. "
            "Ideal for updating just the quantity or amount."
        ),
        request=OrderSerializer,
        responses={
            200: OpenApiResponse(
                response=OrderSerializer,
                description="Order partially updated successfully.",
                examples=[_order_response_example],
            ),
            400: OpenApiResponse(description="Validation error."),
            404: OpenApiResponse(description="Order not found."),
        },
        examples=[
            OpenApiExample(
                name="Partial Update Example",
                summary="Update only the quantity",
                value={"quantity": 5},
                request_only=True,
            )
        ],
        tags=["Orders"],
    ),
    # ── Swagger documentation for DELETE /api/orders/{id}/ ──────────────────
    destroy=extend_schema(
        summary="Delete an Order",
        description=(
            "Permanently delete an order by its ID. "
            "This action cannot be undone. "
            "Returns HTTP 204 No Content on success (no response body)."
        ),
        responses={
            204: OpenApiResponse(description="Order deleted successfully. No content returned."),
            404: OpenApiResponse(description="Order not found."),
        },
        tags=["Orders"],
    ),
)
class OrderDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Handles four endpoints on the /api/orders/{id}/ URL:
      GET    /api/orders/{id}/ → Retrieve a single order by ID
      PUT    /api/orders/{id}/ → Full update (all fields required)
      PATCH  /api/orders/{id}/ → Partial update (only provided fields updated)
      DELETE /api/orders/{id}/ → Delete the order permanently

    HOW RetrieveUpdateDestroyAPIView HANDLES EACH METHOD:

    GET (retrieve):
      1. Extracts 'id' from the URL kwargs
      2. Runs: Order.objects.get(pk=id)
      3. If not found → raises Http404 → DRF returns HTTP 404 Not Found
      4. Serializes the found Order → returns HTTP 200 OK

    PUT (update, full):
      1. Fetches the Order by id (same as GET)
      2. Passes request.data to OrderSerializer(instance, data=request.data)
      3. is_valid() → ALL fields required (partial=False by default)
      4. serializer.save() → calls order.save() → Django ORM runs UPDATE SQL
      5. Returns HTTP 200 OK with the updated order

    PATCH (partial update):
      1. Same as PUT but DRF passes partial=True to the serializer
      2. Only the provided fields are validated and updated
      3. Returns HTTP 200 OK

    DELETE (destroy):
      1. Fetches the Order by id
      2. Calls order.delete() → Django ORM runs: DELETE FROM orders_order WHERE id=X
      3. Returns HTTP 204 No Content (no response body — standard REST convention)

    LOOKUP FIELD:
      By default, DRF uses 'pk' (primary key) to look up objects.
      The URL pattern /api/orders/<int:pk>/ provides 'pk' from the URL.
    """

    queryset = Order.objects.all()
    serializer_class = OrderSerializer
