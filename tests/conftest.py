"""Compatibility adjustments for the Home Assistant test plugin."""

import habluetooth.util

# pytest-homeassistant 2026.11.0 still patches the former recover_adapter name.
# habluetooth has since renamed it to recover_adapter_with_result. Keep the
# legacy patch target as an alias so the upstream autouse fixture can install
# its mock; the alias is only used by the test runner.
habluetooth.util.__dict__.setdefault(
    "recover_adapter",
    habluetooth.util.recover_adapter_with_result,
)
