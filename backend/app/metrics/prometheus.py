"""
Prometheus metrics for CollabCRDT.

Tracks:
- WebSocket connections
- Document updates
- Conflicts detected
- API latency
"""

from prometheus_client import Counter, Histogram, Gauge, generate_latest

# Connection metrics
ws_connections_total = Counter(
    "ws_connections_total",
    "Total WebSocket connections",
    ["room_id"]
)

ws_connections_active = Gauge(
    "ws_connections_active",
    "Currently active WebSocket connections"
)

# Document metrics
document_updates_total = Counter(
    "document_updates_total",
    "Total document updates",
    ["room_id"]
)

document_bytes_total = Counter(
    "document_bytes_total",
    "Total bytes written",
    ["room_id"]
)

# Conflict metrics
conflicts_detected_total = Counter(
    "conflicts_detected_total",
    "Total conflicts detected",
    ["conflict_type"]
)

conflicts_by_severity = Counter(
    "conflicts_by_severity_total",
    "Total conflicts by severity",
    ["severity"]  # 1, 2, or 3
)

# Analysis metrics
analysis_latency_ms = Histogram(
    "analysis_latency_ms",
    "Latency of conflict analysis (ms)",
    buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0)
)

# API metrics
api_request_duration_ms = Histogram(
    "api_request_duration_ms",
    "HTTP request duration (ms)",
    ["method", "endpoint"],
    buckets=(10, 50, 100, 500, 1000)
)

api_requests_total = Counter(
    "api_requests_total",
    "Total API requests",
    ["method", "endpoint", "status"]
)

# Room metrics
rooms_active = Gauge(
    "rooms_active",
    "Currently active rooms"
)

clients_per_room = Histogram(
    "clients_per_room",
    "Clients per room",
    buckets=(1, 2, 5, 10, 20)
)


def get_metrics_text():
    """Return Prometheus-format metrics."""
    return generate_latest()
