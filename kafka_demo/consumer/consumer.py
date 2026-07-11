"""
Order Events Consumer
=====================

FILE: consumer/consumer.py
PURPOSE: A standalone Python application that connects to Kafka, subscribes to
         the 'orders' topic, and processes every OrderCreated event it receives.

THIS FILE IS COMPLETELY INDEPENDENT OF DJANGO.
  It does not import Django. It does not use Django ORM.
  It does not connect to MySQL.
  It only connects to Kafka and reads messages.

  This is the core principle of event-driven architecture:
  Producers and consumers are decoupled. They only share the Kafka topic.

HOW TO RUN THIS:
  Open a NEW terminal window (separate from Django's terminal).
  Make sure the virtual environment is activated.
  Run:
      python consumer/consumer.py

  The consumer will start and block, waiting for messages from Kafka.
  When Django publishes an OrderCreated event, this consumer will print it.

COMMUNICATES WITH:
  - Kafka Broker (localhost:9092) → reads from the 'orders' topic
  - Does NOT communicate with Django, MySQL, or any other service

WHY IS THIS SCRIPT SIMPLE?
  Phase 2 is about understanding the fundamentals:
    - Consumer connects to Kafka
    - Consumer reads a message
    - Consumer processes it (print to console)
  In Phase 3 we will process events more meaningfully (write to a database,
  call another API, etc.). In Phase 4 we'll add error handling and retries.

ASYNCHRONOUS COMMUNICATION EXPLAINED:
  Django publishes the event and immediately returns HTTP 201 to the client.
  Django does NOT wait for this consumer to process the event.
  This consumer processes the event in its own time, in its own process.

  Timeline:
    t=0ms   Client sends POST /api/orders/
    t=10ms  Django validates the request
    t=15ms  Django saves order to MySQL (INSERT SQL)
    t=17ms  Django publishes event to Kafka
    t=18ms  Django returns HTTP 201 Created  ← CLIENT GETS RESPONSE HERE
    ...
    t=50ms  This consumer reads the event from Kafka
    t=51ms  This consumer prints the event details

  The client doesn't wait for t=50ms. It got its response at t=18ms.
  The consumer processes independently, asynchronously.
"""

import json
import sys

from kafka import KafkaConsumer
from kafka.errors import KafkaConnectionError, KafkaError
from kafka.serializer import Deserializer

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────
# These constants configure the consumer's connection to Kafka.
# In a Django project, these would come from settings.py.
# Since this is a standalone script (no Django), we define them here directly.

# The Kafka broker to connect to. Same address as the producer.
KAFKA_BOOTSTRAP_SERVERS = "localhost:9092"

# The topic to subscribe to. Must match EXACTLY what the producer publishes to.
KAFKA_TOPIC = "orders"

# auto_offset_reset determines where the consumer starts reading if it has
# no previously committed offset (i.e., it's a brand new consumer):
#   "earliest" → Start reading from the very first message in the topic
#                (reads all historical messages first, then new ones)
#   "latest"   → Start reading only from NEW messages published after this
#                consumer starts (ignores all historical messages)
# For learning, "earliest" is best — you'll receive events even if the consumer
# starts after some events were already published.
AUTO_OFFSET_RESET = "earliest"


def print_separator() -> None:
    """Prints a visual separator line to make console output readable."""
    print("-" * 50)


def print_event(event_data: dict) -> None:
    """
    Formats and prints an OrderCreated event to the console.

    Args:
        event_data: The deserialized event dict from Kafka.
                    Expected keys: event, order_id, customer_name,
                                   product_name, quantity, amount, created_at
    """
    print()
    print_separator()
    print("[OK] OrderCreated Event Received")
    print_separator()
    print(f"  Event Type   : {event_data.get('event', 'Unknown')}")
    print(f"  Order ID     : {event_data.get('order_id', 'N/A')}")
    print(f"  Customer     : {event_data.get('customer_name', 'N/A')}")
    print(f"  Product      : {event_data.get('product_name', 'N/A')}")
    print(f"  Quantity     : {event_data.get('quantity', 'N/A')}")
    print(f"  Amount       : {event_data.get('amount', 'N/A')}")
    print(f"  Created At   : {event_data.get('created_at', 'N/A')}")
    print_separator()
    print()


class JsonDeserializer(Deserializer):
    """
    A proper Deserializer implementation for kafka-python 3.x.
    Converts raw bytes from Kafka into a Python dict.

    kafka-python 3.x requires deserializers to implement the
    kafka.serializer.Deserializer interface to avoid deprecation warnings.
    """

    def deserialize(self, topic: str, data: bytes) -> dict:
        """
        Deserializes bytes to a Python dict.

        Args:
            topic: The Kafka topic (provided by the interface, not used here)
            data:  Raw bytes from the Kafka message value

        Returns:
            Python dict parsed from the JSON bytes
        """
        if data is None:
            return {}
        # bytes -> str (UTF-8) -> dict
        return json.loads(data.decode("utf-8"))


def create_consumer() -> KafkaConsumer:
    """
    Creates and returns a configured KafkaConsumer instance.

    WHAT DOES KafkaConsumer DO?
      KafkaConsumer connects to the Kafka broker, subscribes to the 'orders'
      topic, and provides a Python iterator over incoming messages.
      When you write: for message in consumer:
        → KafkaConsumer polls the broker for new messages
        → Yields each message one at a time
        → Blocks (waits) when there are no new messages
        → Resumes automatically when new messages arrive

    PARAMETERS EXPLAINED:

    KAFKA_TOPIC (positional arg):
      The topic to subscribe to. You can pass multiple topics:
      KafkaConsumer("orders", "payments") to subscribe to both at once.

    bootstrap_servers:
      Same as the producer — the initial broker to connect to.

    value_deserializer:
      The reverse of the producer's value_serializer.
      Each Kafka message value arrives as bytes.
      We deserialize: bytes → string → Python dict
        bytes  →  .decode('utf-8')  →  JSON string  →  json.loads()  →  dict

    auto_offset_reset:
      Where to start reading if this consumer has never read before.
      "earliest" → read from the beginning of the topic.

    enable_auto_commit:
      If True, the consumer automatically records ("commits") which messages
      it has read. This way, if the consumer restarts, it picks up where it
      left off instead of re-reading everything.
      True is fine for our learning phase.

    group_id:
      Identifies this consumer as part of a "consumer group".
      Even with one consumer, setting a group_id enables offset tracking.
      In Phase 3, we'll explore multiple consumers with the same group_id
      to distribute work (consumer group load balancing).
    """
    return KafkaConsumer(
        KAFKA_TOPIC,                             # Subscribe to the 'orders' topic
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,

        # Deserialize message bytes back to Python dict:
        # Uses our JsonDeserializer class (implements kafka.serializer.Deserializer)
        value_deserializer=JsonDeserializer(),

        # Start from the first message if this is a fresh consumer
        auto_offset_reset=AUTO_OFFSET_RESET,

        # Automatically commit (save) the consumer's read position
        enable_auto_commit=True,

        # Consumer group ID — identifies this consumer application
        # In Phase 3, multiple consumers with the same group_id share
        # the work of processing messages (one per partition)
        group_id="order-service-consumer-group",

        # If the consumer loses connection and can't reconnect within this time,
        # raise an error instead of waiting forever.
        # 10 seconds is a reasonable timeout for local development.
        consumer_timeout_ms=float("inf"),  # Wait forever (infinite patience)
    )


def main() -> None:
    """
    Main entry point for the consumer.

    Connects to Kafka, subscribes to the 'orders' topic, and continuously
    listens for OrderCreated events. Prints each event to the console.

    Press Ctrl+C to stop the consumer gracefully.
    """
    print()
    print("=" * 50)
    print("  Order Service - Kafka Consumer")
    print("  Phase 2 - Learning Project")
    print("=" * 50)
    print(f"\n[*] Connecting to Kafka at {KAFKA_BOOTSTRAP_SERVERS}...")
    print(f"[*] Subscribing to topic: '{KAFKA_TOPIC}'")
    print(f"[*] Offset reset: {AUTO_OFFSET_RESET}")

    try:
        # Create the KafkaConsumer — this connects to the broker
        consumer = create_consumer()
        print("\n[+] Connected to Kafka successfully!")
        print(f"[*] Waiting for orders on topic '{KAFKA_TOPIC}'... (Ctrl+C to stop)\n")

    except KafkaConnectionError:
        # This error means Kafka is not running or not reachable at KAFKA_BOOTSTRAP_SERVERS
        print(
            "\n[x] ERROR: Cannot connect to Kafka broker!\n"
            f"    Is Kafka running at {KAFKA_BOOTSTRAP_SERVERS}?\n"
            "    Start Kafka with:\n"
            "    .\\bin\\windows\\kafka-server-start.bat .\\config\\server.properties\n"
        )
        sys.exit(1)

    except KafkaError as e:
        print(f"\n[x] Kafka error during startup: {e}")
        sys.exit(1)

    # ─────────────────────────────────────────────────────────────────────────
    # MAIN CONSUMER LOOP
    # ─────────────────────────────────────────────────────────────────────────
    # This is the heart of the consumer.
    #
    # HOW "for message in consumer" WORKS:
    #   KafkaConsumer is a Python iterator. Iterating over it:
    #   1. Calls poll() internally to ask Kafka: "Any new messages?"
    #   2. If there are messages -> yields them one by one
    #   3. If there are no messages -> BLOCKS and waits (does not spin)
    #   4. When new messages arrive -> yields them immediately
    #   5. Repeats forever
    #
    # Each 'message' object has:
    #   message.topic     -> "orders" (the topic name)
    #   message.partition -> 0 (the partition number, Phase 3 topic)
    #   message.offset    -> 0, 1, 2, ... (sequential position in topic)
    #   message.key       -> bytes (the message key, or None)
    #   message.value     -> dict (already deserialized by value_deserializer)
    #   message.timestamp -> unix timestamp in milliseconds
    try:
        for message in consumer:
            # message.value is already a Python dict (deserialized by value_deserializer)
            event_data = message.value

            # Log message metadata (partition + offset) for learning purposes
            # In a production system, this helps trace exactly which message
            # caused an issue if something goes wrong
            print(
                f"[<] Message received | "
                f"partition={message.partition} | "
                f"offset={message.offset}"
            )

            # Check the event type — good practice even when there's only one type
            # In Phase 3, multiple event types will flow through this same topic
            event_type = event_data.get("event")

            if event_type == "OrderCreated":
                # Process the OrderCreated event
                print_event(event_data)

            else:
                # Unknown event type — log and skip
                # This is important: never crash on unknown events
                print(f"[?] Unknown event type: '{event_type}' — skipping\n")

    except KeyboardInterrupt:
        # Ctrl+C was pressed — graceful shutdown
        print("\n\n[*] Shutdown signal received. Stopping consumer...")

    except KafkaError as e:
        print(f"\n[✗] Kafka error while consuming: {e}")

    finally:
        # Always close the consumer when done.
        # This sends a "leave group" message to Kafka so the broker knows
        # this consumer is gone. Without this, Kafka waits for a timeout
        # before reassigning partitions.
        consumer.close()
        print("[✓] Consumer closed. Goodbye!\n")


# ─────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────
# if __name__ == "__main__": ensures that main() only runs when this file is
# executed directly (python consumer.py), not when it's imported as a module.
if __name__ == "__main__":
    main()
