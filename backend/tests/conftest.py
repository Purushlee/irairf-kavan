import pytest

# The monitoring/EventBus app was removed from this lean, spec-aligned build.
# Auth/order events are logged directly via apps.audit.models.AuditEvent instead,
# so no global mocking of an event bus is required anymore.
