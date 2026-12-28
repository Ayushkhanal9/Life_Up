"""Number boxes that turn into a scroll wheel in place (v2.2), like the iPhone date picker.

Tap a box and it grows into a small wheel right where it is. The value updates
as you scroll. Tapping anywhere else (or another box) shrinks it back.
Press and hold a box to type a number that isn't on the wheel.
"""

from collections.abc import Callable

import flet as ft

from life_up.core import lifting as rules
from life_up.ui import theme as t

ROW_H = 32  # height of one number on the wheel
BOX_H = 36
TIME_W = 100  # an open seconds box holds two wheels, min and sec
OPEN_H = 112  # room for the picked number and a neighbour on each side


class WheelGroup:
    """Remembers which box is open, so only one is a wheel at a time."""

    def __init__(self, page: ft.Page):
        self.page = page
        self.current: NumberBox | None = None

    def open(self, box: "NumberBox", typing: bool = False) -> None:
        self.close(update=False)
        self.current = box
        box.expand(typing)
        self.page.update()

    def close(self, _e=None, update: bool = True) -> None:
        if self.current is None:
            return
        self.current.collapse()
        self.current = None
        if update:
            self.page.update()


class NumberBox:
    """One number: a small box that becomes a wheel when tapped.

    `choices` maps the current value to the numbers on the wheel. `on_change`
    gets each new value. With `unit="sec"` the box opens as two wheels, min and sec.
    """

    def __init__(
        self,
        group: WheelGroup,
        value: float,
        choices: Callable[[float], list[float]],
        on_change: Callable[[float], None],
        unit: str | None = None,
        width: int = 64,
    ):
        self.group = group
        self.value = value
        self.choices = choices
        self.on_change = on_change
        self.unit = unit
        self.width = width
        self.text = ft.Text(size=15, font_family="BodyBold", color=t.TEXT)
        self.control = ft.Container(
            width=width,
            height=BOX_H,
            border_radius=10,
            alignment=ft.Alignment.CENTER,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            animate=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
        )
        self.collapse()

    def set(self, value: float) -> None:
        """Show a value without calling on_change."""
        self.value = value
        self.text.value = rules.format_amount(value, self.unit)

    def _picked(self, value: float) -> None:
        self.set(value)
        self.on_change(value)
        self.group.page.update()

    # ---------- the two states ----------

    def collapse(self) -> None:
        self.set(self.value)
        box = self.control
        box.content = self.text
        box.width, box.height = self.width, BOX_H
        box.bgcolor = ft.Colors.with_opacity(0.06, "#FFFFFF")
        box.border = None
        box.on_click = lambda e: self.group.open(self)
        box.on_long_press = lambda e: self.group.open(self, typing=True)

    def expand(self, typing: bool = False) -> None:
        box = self.control
        box.on_click = box.on_long_press = None
        box.bgcolor = ft.Colors.with_opacity(0.12, t.ACCENT)
        box.border = ft.Border.all(1.2, ft.Colors.with_opacity(0.7, t.ACCENT))
        if typing:
            box.content = self._text_field()
        elif self.unit == "sec":
            box.content = self._time_wheels()
            box.width, box.height = max(self.width, TIME_W), OPEN_H
        else:
            box.content = self._wheel(self.choices(self.value), self.value, self._picked)
            box.height = OPEN_H

    def _wheel(self, choices: list[float], value: float, picked) -> ft.CupertinoPicker:
        return ft.CupertinoPicker(
            [
                ft.Container(
                    ft.Text(f"{c:g}", size=17, font_family="BodyBold", color=t.TEXT),
                    alignment=ft.Alignment.CENTER,
                )
                for c in choices
            ],
            selected_index=choices.index(value),
            item_extent=ROW_H,
            height=OPEN_H,
            selection_overlay=ft.Container(bgcolor=ft.Colors.with_opacity(0.18, t.ACCENT)),
            on_change=lambda e: picked(choices[int(e.data)]),
        )

    def _time_wheels(self) -> ft.Control:
        time = dict(zip(("min", "sec"), divmod(int(self.value), 60), strict=True))

        def part(key: str, highest: int) -> ft.Control:
            def picked(v):
                time[key] = int(v)
                self._picked(time["min"] * 60 + time["sec"])

            return ft.Row(
                [
                    ft.Container(
                        self._wheel(rules.count_choices(0, highest, time[key]), time[key], picked),
                        expand=True,
                    ),
                    ft.Text(key[0], size=11, color=t.TEXT_DIM, width=10),
                ],
                spacing=0,
                expand=True,
            )

        return ft.Row([part("min", 30), part("sec", 59)], spacing=0)

    def _text_field(self) -> ft.TextField:
        def typed(e):
            try:
                value = float(e.control.value)
            except ValueError:  # empty or just "."
                return
            if value >= self.choices(self.value)[0]:
                self._picked(value if decimals else int(value))

        decimals = not all(float(c).is_integer() for c in self.choices(self.value))
        return ft.TextField(
            value=f"{self.value:g}" if self.value else "",
            autofocus=True,
            text_align=ft.TextAlign.CENTER,
            text_size=15,
            dense=True,
            border=ft.InputBorder.NONE,
            content_padding=ft.Padding.symmetric(horizontal=4, vertical=8),
            keyboard_type=ft.KeyboardType.NUMBER,
            input_filter=ft.InputFilter(r"^[0-9]*\.?[0-9]*$") if decimals else ft.NumbersOnlyInputFilter(),
            on_change=typed,
            on_submit=self.group.close,
        )


def amount_choices(unit: str | None) -> Callable[[float], list[float]]:
    """The numbers for reps (1-50) or minutes (1-180). Seconds build their own two wheels."""
    highest = {"min": 180, "sec": 1800}.get(unit, 50)
    return lambda value: rules.count_choices(1, highest, int(value))
