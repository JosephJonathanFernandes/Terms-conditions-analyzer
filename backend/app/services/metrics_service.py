"""Prometheus metrics service.

Exposes a /metrics endpoint for production observability.
Tracks request counts, latency, errors, ingestion volume, and active analyses.
"""

from __future__ import annotations

import time
from typing import Callable

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    Gauge,
    generate_latest,
)

# Counters
REQUESTS_TOTAL = Counter(
    "clauseclear_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

REQUESTS_FAILED_TOTAL = Counter(
    "clauseclear_requests_failed_total",
    "Total failed HTTP requests",
    ["method", "endpoint", "status"],
)

INGESTIONS_TOTAL = Counter(
    "clauseclear_ingestions_total",
    "Total document ingestion attempts",
    ["source_type", "status"],
)

ANALYSES_TOTAL = Counter(
    "clauseclear_analyses_total",
    "Total analysis runs",
    ["llm_mode", "status"],
)

CLAUSES_DETECTED_TOTAL = Counter(
    "clauseclear_clauses_detected_total",
    "Total clauses detected",
    ["category", "risk_level"],
)

# Histograms
REQUEST_DURATION_SECONDS = Histogram(
    "clauseclear_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
)

EXTRACTION_DURATION_SECONDS = Histogram(
    "clauseclear_extraction_duration_seconds",
    "Document extraction duration in seconds",
    ["source_type"],
)

ANALYSIS_DURATION_SECONDS = Histogram(
    "clauseclear_analysis_duration_seconds",
    "Document analysis duration in seconds",
)

# Gauges
ACTIVE_ANALYSES = Gauge(
    "clauseclear_active_analyses",
    "Number of analyses currently in progress",
)

TOTAL_DOCUMENTS = Gauge(
    "clauseclear_total_documents",
    "Total number of documents stored",
)

TOTAL_ANALYSES = Gauge(
    "clauseclear_total_analyses",
    "Total number of analyses stored",
)


def record_request(method: str, endpoint: str, status: str, duration: float) -> None:
    REQUESTS_TOTAL.labels(method=method, endpoint=endpoint, status=status).inc()
    REQUEST_DURATION_SECONDS.labels(method=method, endpoint=endpoint).observe(duration)
    if status.startswith("4") or status.startswith("5"):
        REQUESTS_FAILED_TOTAL.labels(
            method=method, endpoint=endpoint, status=status
        ).inc()


def record_ingestion(source_type: str, status: str) -> None:
    INGESTIONS_TOTAL.labels(source_type=source_type, status=status).inc()


def record_analysis(llm_mode: str, status: str) -> None:
    ANALYSES_TOTAL.labels(llm_mode=llm_mode, status=status).inc()


def record_clause(category: str, risk_level: str) -> None:
    CLAUSES_DETECTED_TOTAL.labels(category=category, risk_level=risk_level).inc()


def record_extraction(duration: float, source_type: str) -> None:
    EXTRACTION_DURATION_SECONDS.labels(source_type=source_type).observe(duration)


def record_analysis_duration(duration: float) -> None:
    ANALYSIS_DURATION_SECONDS.observe(duration)


def set_active_analyses(count: int) -> None:
    ACTIVE_ANALYSES.set(count)


def set_total_documents(count: int) -> None:
    TOTAL_DOCUMENTS.set(count)


def set_total_analyses(count: int) -> None:
    TOTAL_ANALYSES.set(count)


def metrics_output() -> tuple[bytes, str]:
    """Return Prometheus metrics output and content type."""
    return generate_latest(), CONTENT_TYPE_LATEST
