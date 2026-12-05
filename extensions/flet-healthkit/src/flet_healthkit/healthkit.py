"""Python side of the HealthKit bridge.

Each method sends a message to the Dart side (lib/src/healthkit.dart), which calls
Apple's HealthKit through the `health` Flutter package and sends the answer back.
"""

import json
from datetime import datetime
from typing import Any

import flet as ft

# What Life Up reads. Names match the `health` package's HealthDataType enum.
DEFAULT_TYPES = ["WORKOUT", "ACTIVE_ENERGY_BURNED", "BASAL_ENERGY_BURNED", "WEIGHT"]


@ft.control("HealthKit")
class HealthKit(ft.Service):
    """Read-only access to Apple Health. Create it once, after the page exists."""

    async def request_access(self, types: list[str] | None = None) -> bool:
        """Show Apple's Health permission sheet (only the first time).

        Note: iOS never tells apps whether *read* access was granted (privacy).
        True only means the sheet was handled; denied data just comes back empty.
        """
        return bool(await self._invoke_method("request_access", {"types": types or DEFAULT_TYPES}))

    async def read(
        self, start: datetime, end: datetime, types: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """All samples between start and end, as small dicts (see healthkit.dart for the shape)."""
        raw = await self._invoke_method(
            "read",
            {
                "types": types or DEFAULT_TYPES,
                "start": int(start.timestamp() * 1000),
                "end": int(end.timestamp() * 1000),
            },
            timeout=120,  # a first sync can read a lot of samples
        )
        return json.loads(raw) if raw else []
