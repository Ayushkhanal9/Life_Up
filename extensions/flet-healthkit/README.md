# flet-healthkit

A tiny Flet extension that lets Python read Apple Health on iPhone.

- **Python half** (`src/flet_healthkit/`): a `HealthKit` service with two async methods,
  `request_access()` and `read(start, end)`.
- **Dart half** (`src/flutter/flet_healthkit/`): wraps the [`health`](https://pub.dev/packages/health)
  Flutter package, which talks to HealthKit.

Only works in an app built with `flet build ipa` (or `ios-simulator`). On a Mac or in a
browser the Dart half isn't there, so Life Up never creates the service outside iOS.
