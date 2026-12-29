"""Python side of the notification bridge (Dart side: lib/src/notifier.dart)."""

from datetime import datetime

import flet as ft


@ft.control("Notifier")
class Notifier(ft.Service):
    """Local notifications. Create it once, after the page exists."""

    async def request_permission(self) -> bool:
        """Apple's "Allow notifications?" sheet. Only shows the first time."""
        return bool(await self._invoke_method("request_permission", timeout=120))

    async def show(self, id: int, title: str, body: str) -> None:
        """A quiet banner right now."""
        await self._invoke_method("show", {"id": id, "title": title, "body": body})

    async def schedule(self, id: int, title: str, body: str, at: datetime) -> None:
        """A banner with the default sound at `at`, even if the app is closed."""
        ms = int(at.timestamp() * 1000)
        await self._invoke_method("schedule", {"id": id, "title": title, "body": body, "at": ms})

    async def cancel(self, id: int) -> None:
        await self._invoke_method("cancel", {"id": id})

    async def cancel_all(self) -> None:
        await self._invoke_method("cancel_all")
