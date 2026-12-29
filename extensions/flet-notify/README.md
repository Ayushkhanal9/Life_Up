# flet-notify

A tiny Flet extension for local notifications on iPhone, used by Life Up's Focus timer.
Python calls `Notifier` (src/flet_notify/notify.py); the Dart side
(src/flutter/flet_notify/lib/src/notifier.dart) passes the calls to the
[flutter_local_notifications](https://pub.dev/packages/flutter_local_notifications) package.

- `request_permission()` shows Apple's "Allow notifications?" sheet (first time only)
- `show(id, title, body)` posts a quiet banner right now
- `schedule(id, title, body, at)` posts one with the default sound at `at`, even if the
  app is closed or the phone is locked (iOS delivers it, the app doesn't need to run)
- `cancel(id)` / `cancel_all()` remove pending and shown ones

Only the iPhone build includes it (see `[tool.flet.ios]` in the app's pyproject.toml).
