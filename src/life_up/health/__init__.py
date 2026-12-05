"""Getting Apple Health / Apple Watch data into Life Up.

Apple only lets iPhone and Watch apps read Health data, so the laptop gets it
as files. Every reader here turns its file into the same `HealthBatch`
(the "adapter" pattern), so the rest of the app doesn't care where data came from:

- `apple_export.py`  the export.zip from iPhone Health > profile > Export All Health Data
- `json_feed.py`     JSON from the Health Auto Export app, or from an iOS Shortcut
- `inbox.py`         watches an iCloud Drive folder and imports new files automatically
"""

from life_up.health.records import HealthBatch, ImportedEnergy, ImportedWeight, ImportedWorkout

__all__ = ["HealthBatch", "ImportedEnergy", "ImportedWeight", "ImportedWorkout"]
