"""Entry point for `flet build` (the iPhone app). On the Mac, `uv run life-up` is used instead."""

import flet as ft

from life_up.ui.app import main

ft.run(main)
