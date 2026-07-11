"""
Kafka Producer Service
======================

FILE: orders/kafka_producer.py
PURPOSE: Provides a clean, reusable interface for publishing events to Kafka.
         All Kafka producer logic lives here — views simply call one function.

COMMUNICATES WITH:
  - settings.py → Reads KAFKA_BOOTSTRAP_SERVERS and KAFKA_TOPIC_ORDERS
  - views.py    → OrderListCreateView calls publish_order_created_event()
  - Kafka Broker (localhost:9092) → Events are sent over TCP

WHY THIS FILE EXISTS:
  Django views should be responsible for handling HTTP requests, not for
  knowing how to connect to Kafka, serialize JSON, or handle broker errors.
  By encapsulating all Kafka logic here:
    1. Views stay simple (one function call)
    2. Producer logic can be tested independently
    3. If kafka-python's API changes, only this file needs updating
    4. Error handling is centralized — all views benefit from it automatically

WHAT IS kafka-python?
  kafka-python is a pure-Python Kafka client library. It provides:
    - KafkaProducer: Sends messages to Kafka topics
    - KafkaConsumer: Reads messages from Kafka topics
  We use only KafkaProducer here. KafkaConsumer is used in consumer/consumer.py

HOW SERIALIZATION WORKS:
  Kafka messages are always sent as BYTES (raw binary data).
  We serialize our Python dict → JSON string → UTF-8 bytes before sending.
  The consumer reverses this: bytes → JSON string → Python dict.

  Python dict  →  json.dumps()  →  JSON string  →  .encode('utf-8')  →  bytes
  {"event":"OrderCreated", ...}  →  '{"event":"OrderCreated",...}'  →  b'{"event":...'

FUTURE PHASES:
  In Phase 3 we will add:
    - Message keys (for partitioning by customer or order ID)
    - Acks configuration (for delivery guarantees)
  In Phase 4 we will add:
    - Retry logic
    - Dead Letter Queue handling
  None of those changes affect views.py — they only affect this file.
"""

import json
import logging

from django.conf import settings
from kafka import KafkaProducer
from kafka.errors import KafkaError

# Get a logger for this module.
# logging.getLogger(__name__) creates a logger named "orders.kafka_producer"
# which Python's logging system can route to files, console, etc.
# For now it prints to console (Django's default logging).
logger = logging.getLogger(__name__)


def _get_producer() -> KafkaProducer:
    """
    Creates and returns a configured KafkaProducer instance.

    WHY A PRIVATE FUNCTION (_get_producer)?
      We prefix with _ to signal "this is an internal helper, not part of the
      public API of this module". External code should only call
      publish_order_created_event(), not _get_producer() directly.

    WHY CREATE A NEW PRODUCER PER CALL?
      For simplicity in Phase 2. A production system would maintain a long-lived
      producer instance (a singleton or connection pool) to avoid the overhead of
      reconnecting on every request. We'll address this in later phases.

    WHAT DO THESE SETTINGS MEAN?

    bootstrap_servers:
      The Kafka broker address(es) to connect to initially.
      "Bootstrap" means this is just the first contact point — once connected,
      Kafka tells the client about all other brokers in the cluster.
      We use 'localhost:9092' which is Kafka's default.

    value_serializer:
      A callable that converts the Python object (dict) you pass to
      producer.send() into bytes. Kafka only understands bytes.
      lambda v: json.dumps(v).encode('utf-8') does this:
        1. json.dumps(v) → converts dict to JSON string: '{"event": "OrderCreated", ...}'
        2. .encode('utf-8') → converts string to bytes: b'{"event": "OrderCreated", ...}'

    key_serializer:
      Same idea but for the message key (used for partitioning in Phase 3).
      We serialize the key as UTF-8 bytes too.

    acks:
      Controls when Kafka considers a message "sent":
        acks=0 → Fire and forget. Don't wait for any acknowledgement. Fastest, least safe.
        acks=1 → Wait for the leader broker to confirm. Good balance. (our choice)
        acks='all' → Wait for ALL replica brokers to confirm. Safest, slowest.
      For learning, acks=1 is fine.

    request_timeout_ms:
      How long to wait for a response from the Kafka broker before giving up.
      5000ms = 5 seconds. If Kafka doesn't respond in 5 seconds, raise an error.
      This prevents Django from hanging indefinitely if Kafka is unreachable.
    """
    return KafkaProducer(
        # Read the broker address from Django settings (not hardcoded)
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,

        # Serialize values: Python dict → JSON string → UTF-8 bytes
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),

        # Serialize keys: string → UTF-8 bytes (for future partitioning)
        key_serializer=lambda k: k.encode("utf-8") if k else None,

        # Wait for leader broker acknowledgement before considering message sent
        acks=1,

        # Timeout after 5 seconds if broker is unreachable
        request_timeout_ms=5000,
    )


def publish_order_created_event(order_data: dict) -> None:
    """
    Publishes an OrderCreated event to the Kafka 'orders' topic.

    This is the ONLY public function in this module.
    It is called from OrderListCreateView.create() in views.py
    immediately after an order is successfully saved to MySQL.

    WHAT THIS FUNCTION DOES:
      1. Builds the event payload (a Python dict)
      2. Creates a KafkaProducer
      3. Sends the event to the 'orders' Kafka topic
      4. Flushes to ensure the message is actually sent (not just buffered)
      5. Handles errors gracefully — if Kafka is down, logs a warning
         but does NOT raise an exception (the order was already saved to MySQL)

    Args:
        order_data (dict): The serialized order data from the API response.
                           This is the dict that OrderSerializer.data returns.
                           Contains: id, customer_name, product_name, quantity,
                                     amount, created_at

    WHY DON'T WE RAISE AN EXCEPTION IF KAFKA FAILS?
      The order is already saved to MySQL before this function is called.
      If publishing fails, the order still exists in the database — only the
      event notification was lost.
      In Phase 2 (learning), we log the error and move on.
      In Phase 4, we will add retry logic and a Dead Letter Queue to handle
      this scenario properly in production.

    WHY IS THE EVENT PAYLOAD NOT THE SAME AS order_data DIRECTLY?
      Best practice: Events should be explicit about what happened.
      Adding an "event" field ("OrderCreated") makes it clear to consumers
      what type of event this is. When you have multiple event types on the
      same topic, consumers need to know which type to process.
    """
    # ─────────────────────────────────────────────────────────────────────────
    # BUILD THE EVENT PAYLOAD
    # ─────────────────────────────────────────────────────────────────────────
    # The event payload is the message that gets published to Kafka.
    # It contains the most important business data consumers need.
    #
    # WHY INCLUDE "event" field?
    #   In real systems, multiple event types share one topic
    #   (e.g., "OrderCreated", "OrderUpdated", "OrderCancelled").
    #   Consumers inspect the "event" field to decide how to handle the message.
    #
    # WHY NOT JUST FORWARD order_data AS-IS?
    #   order_data contains "amount" as a string (because DecimalField serializes
    #   to string in DRF to avoid floating-point precision loss). We convert it
    #   to float for the event payload since consumers typically need a number.
    event_payload = {
        "event": "OrderCreated",                     # Event type identifier
        "order_id": order_data["id"],                # The new order's primary key
        "customer_name": order_data["customer_name"],
        "product_name": order_data["product_name"],
        "quantity": order_data["quantity"],
        "amount": float(order_data["amount"]),        # Convert "149.99" → 149.99
        "created_at": order_data["created_at"],      # ISO 8601 UTC timestamp string
    }

    # ─────────────────────────────────────────────────────────────────────────
    # PUBLISH TO KAFKA
    # ─────────────────────────────────────────────────────────────────────────
    producer = None  # Initialize to None so we can check in finally block
    try:
        # Create the producer (connects to Kafka broker)
        producer = _get_producer()

        # producer.send() is NON-BLOCKING — it adds the message to an internal
        # buffer and returns a Future object immediately.
        # The actual network send happens in a background thread.
        #
        # topic: which Kafka topic to write to ("orders")
        # key:   optional message key — used for partitioning (Phase 3)
        #        We use the order_id as key so all events for the same order
        #        go to the same partition (ensures ordering per order)
        # value: the event payload (dict) — value_serializer converts it to bytes
        future = producer.send(
            topic=settings.KAFKA_TOPIC_ORDERS,
            key=str(event_payload["order_id"]),  # Key = order ID as string
            value=event_payload,                  # Value = our event dict
        )

        # producer.flush() BLOCKS until all buffered messages are sent to Kafka
        # and acknowledged. Without flush(), the producer might buffer the message
        # and send it later (or never, if the process exits first).
        # For an HTTP request context, we always flush to guarantee delivery.
        producer.flush()

        # Verify the future completed without error
        # future.get() raises KafkaError if the send failed
        record_metadata = future.get(timeout=5)

        # Log success: shows topic, partition, and offset of the published message
        # This is extremely useful for debugging — you can trace every published event
        logger.info(
            "OrderCreated event published | "
            "order_id=%s | topic=%s | partition=%s | offset=%s",
            event_payload["order_id"],
            record_metadata.topic,
            record_metadata.partition,
            record_metadata.offset,
        )

    except KafkaError as e:
        # KafkaError covers: broker unavailable, topic doesn't exist,
        # authentication failure, network timeout, etc.
        #
        # We LOG the error but do NOT re-raise it.
        # The HTTP response (201 Created) has already been prepared.
        # The order is safely in MySQL. Only the Kafka event was lost.
        #
        # In Phase 4, we will implement retry logic and a Dead Letter Queue
        # to handle this properly in production.
        logger.warning(
            "Failed to publish OrderCreated event to Kafka | "
            "order_id=%s | error=%s",
            event_payload.get("order_id", "unknown"),
            str(e),
        )

    except Exception as e:
        # Catch any unexpected error (network issues, serialization errors, etc.)
        # Same approach: log it, don't crash the API response.
        logger.warning(
            "Unexpected error publishing to Kafka | "
            "order_id=%s | error=%s",
            event_payload.get("order_id", "unknown"),
            str(e),
        )

    finally:
        # Always close the producer to release the network connection.
        # Without this, connections would accumulate and eventually exhaust
        # the system's network resources.
        if producer is not None:
            producer.close()
