"""Life Up: a gamified personal growth tracker."""


def main() -> None:
    """Entry point for `uv run life-up`: opens the desktop app."""
    import flet as ft

    from life_up.ui.app import main as app_main
    from life_up.ui.theme import ASSETS_DIR

    ft.run(app_main, assets_dir=str(ASSETS_DIR))
