"""Focus timer (v1.3): a full-screen Pomodoro session with a warm "sun lamp" glow.

25 min focus, 5 min break, 15 min break after every 4th session. A finished
focus session gives +10 XP and +INT (see `Game.complete_focus`). Time is
worked out from the start clock, so leaving the app doesn't break it.

How it's built: the whole screen is one layer in `page.overlay`, on top of
the tabs. Two small loops run while it's open: `_tick` (every second, updates
the ring) and `_drift` (every few seconds, slides the warm light blobs around).
"""

import asyncio
import random
from datetime import datetime

import flet as ft

from life_up.ui import theme as t

FOCUS_MIN, SHORT_BREAK_MIN, LONG_BREAK_MIN, SET_SIZE = 25, 5, 15, 4

# Sun-lamp palette: warm, never one flat colour.
LAMP_BASE = ["#F59E0B", "#F97316", "#EA580C"]
LAMP_BLOBS = ["#FDE68A", "#FFB347", "#FB923C", "#FEF3C7", "#F97316"]
INK = "#3B1706"  # dark warm brown for text on the bright lamp
INK_SOFT = ft.Colors.with_opacity(0.65, INK)


class FocusScreen:
    def __init__(self, app):
        self.app = app
        self.page = app.page
        self.phase = "ready"  # ready | focus | break
        self.session = 1  # which session of the set of 4
        self.phase_start: datetime | None = None
        self.phase_minutes = FOCUS_MIN
        self.paused_at: datetime | None = None
        self.paused_seconds = 0.0
        self.focus_started: datetime | None = None
        self.open = False
        self.done_today = 0

        self.blobs = [self._blob(c) for c in LAMP_BLOBS]
        self.ring = ft.ProgressRing(
            value=1.0,
            width=260,
            height=260,
            stroke_width=10,
            color=INK,
            bgcolor=ft.Colors.with_opacity(0.18, "#FFFFFF"),
            stroke_cap=ft.StrokeCap.ROUND,
        )
        self.time_text = ft.Text(f"{FOCUS_MIN:02d}:00", size=64, font_family="Display", color=INK)
        self.phase_text = ft.Text("READY", size=13, font_family="BodyBold", color=INK_SOFT)
        self.label = ft.TextField(
            hint_text="What are you working on?",
            text_align=ft.TextAlign.CENTER,
            border_color=ft.Colors.with_opacity(0.35, INK),
            focused_border_color=INK,
            color=INK,
            hint_style=ft.TextStyle(color=INK_SOFT),
            cursor_color=INK,
            border_radius=16,
            width=320,
        )
        self.dots = ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=10)
        self.main_btn = ft.FilledButton(
            "Start focus",
            icon=ft.Icons.PLAY_ARROW_ROUNDED,
            on_click=self._main_click,
            style=ft.ButtonStyle(
                bgcolor=INK,
                color="#FFF7E6",
                padding=ft.Padding.symmetric(horizontal=28, vertical=16),
                shape=ft.RoundedRectangleBorder(radius=18),
            ),
        )
        self.side_btn = ft.TextButton("Give up", on_click=self._give_up, style=ft.ButtonStyle(color=INK))
        self.reward = ft.Text("Finish a session: +10 XP, +INT", size=13, color=INK_SOFT)

        center = ft.Column(
            [
                ft.Row(
                    [
                        ft.Text("FOCUS · INT", size=13, font_family="BodyBold", color=INK_SOFT),
                        ft.IconButton(ft.Icons.CLOSE_ROUNDED, icon_color=INK, on_click=self._close),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(expand=True),
                ft.Stack(
                    [
                        self.ring,
                        ft.Container(
                            ft.Column(
                                [self.time_text, self.phase_text],
                                spacing=0,
                                tight=True,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                            width=260,
                            height=260,
                            alignment=ft.Alignment.CENTER,
                        ),
                    ],
                    width=260,
                    height=260,
                ),
                ft.Container(height=18),
                self.label,
                self.dots,
                ft.Container(height=6),
                self.main_btn,
                self.side_btn,
                self.reward,
                ft.Container(expand=True),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
            expand=True,
        )
        self.layer = ft.Container(
            left=0,
            top=0,
            right=0,
            bottom=0,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=LAMP_BASE
            ),
            content=ft.Stack(
                [
                    *self.blobs,
                    ft.SafeArea(ft.Container(center, padding=20, expand=True), expand=True),
                ],
                expand=True,
            ),
            opacity=0.0,
            animate_opacity=ft.Animation(400),
        )
        self._render()

    # ---------- the warm light ----------

    def _blob(self, color: str) -> ft.Container:
        size = random.randint(380, 620)
        return ft.Container(
            width=size,
            height=size,
            left=random.uniform(-250, 300),
            top=random.uniform(-250, 600),
            border_radius=size,
            gradient=ft.RadialGradient(
                colors=[ft.Colors.with_opacity(0.85, color), ft.Colors.with_opacity(0, color)]
            ),
            scale=1.0,
            animate_position=ft.Animation(7000, ft.AnimationCurve.EASE_IN_OUT),
            animate_scale=ft.Animation(7000, ft.AnimationCurve.EASE_IN_OUT),
        )

    async def _drift(self) -> None:
        """Slowly move and 'breathe' the light blobs, so the glow is never one flat colour."""
        while self.open:
            w = self.page.width or 400
            h = self.page.height or 800
            for b in self.blobs:
                b.left = random.uniform(-b.width / 2, w - b.width / 2)
                b.top = random.uniform(-b.height / 2, h - b.height / 2)
                b.scale = random.uniform(0.8, 1.25)
            self.page.update()
            await asyncio.sleep(6)

    # ---------- the clock ----------

    def _elapsed(self) -> float:
        if self.phase_start is None:
            return 0.0
        end = self.paused_at or datetime.now()
        return (end - self.phase_start).total_seconds() - self.paused_seconds

    def _remaining(self) -> float:
        return max(0.0, self.phase_minutes * 60 - self._elapsed())

    async def _tick(self) -> None:
        while self.open:
            if self.phase in ("focus", "break") and self.paused_at is None and self._remaining() <= 0:
                self._phase_over()
            self._render()
            self.page.update()
            await asyncio.sleep(1)

    def _start_phase(self, phase: str, minutes: int) -> None:
        self.phase, self.phase_minutes = phase, minutes
        self.phase_start, self.paused_at, self.paused_seconds = datetime.now(), None, 0.0
        if phase == "focus":
            self.focus_started = self.phase_start

    def _phase_over(self) -> None:
        if self.phase == "focus":
            before = self.app.game.status()
            xp = self.app.game.complete_focus(self.focus_started, FOCUS_MIN, self.label.value or "")
            self.done_today += 1
            self.app.toast(f"Focus done! +{xp} XP, +INT", t.GOLD, ft.Icons.PSYCHOLOGY_ROUNDED)
            self.app.after_xp_change(before)
            long_break = self.session % SET_SIZE == 0
            self._start_phase("break", LONG_BREAK_MIN if long_break else SHORT_BREAK_MIN)
        else:  # break over: wait for the next session
            self.session = self.session % SET_SIZE + 1
            self.phase, self.phase_start, self.phase_minutes = "ready", None, FOCUS_MIN

    # ---------- buttons ----------

    def _main_click(self, _e=None) -> None:
        if self.phase == "ready":
            self._start_phase("focus", FOCUS_MIN)
        elif self.paused_at is None:  # pause
            self.paused_at = datetime.now()
        else:  # resume
            self.paused_seconds += (datetime.now() - self.paused_at).total_seconds()
            self.paused_at = None
        self._render()
        self.page.update()

    def _give_up(self, _e=None) -> None:
        if self.phase == "focus":
            minutes = self._elapsed() / 60
            if minutes >= 1:
                self.app.game.abandon_focus(self.focus_started, round(minutes, 1), self.label.value or "")
            self.phase, self.phase_start = "ready", None
        elif self.phase == "break":  # "Skip break"
            self._skip_break()
        self._render()
        self.page.update()

    def _skip_break(self) -> None:
        self.session = self.session % SET_SIZE + 1
        self.phase, self.phase_start, self.phase_minutes = "ready", None, FOCUS_MIN

    # ---------- drawing ----------

    def _render(self) -> None:
        left = self._remaining() if self.phase != "ready" else FOCUS_MIN * 60
        mins, secs = divmod(round(left), 60)
        self.time_text.value = f"{mins:02d}:{secs:02d}"
        self.ring.value = left / (self.phase_minutes * 60) if self.phase != "ready" else 1.0
        paused = self.paused_at is not None
        if self.phase == "ready":
            self.phase_text.value = f"SESSION {self.session} OF {SET_SIZE}"
            self.main_btn.content, self.main_btn.icon = "Start focus", ft.Icons.PLAY_ARROW_ROUNDED
            self.side_btn.visible = False
        elif self.phase == "focus":
            self.phase_text.value = "PAUSED" if paused else "FOCUS"
            self.main_btn.content = "Resume" if paused else "Pause"
            self.main_btn.icon = ft.Icons.PLAY_ARROW_ROUNDED if paused else ft.Icons.PAUSE_ROUNDED
            self.side_btn.content, self.side_btn.visible = "Give up", True
        else:
            long_break = self.phase_minutes == LONG_BREAK_MIN
            self.phase_text.value = "PAUSED" if paused else ("LONG BREAK" if long_break else "BREAK")
            self.main_btn.content = "Resume" if paused else "Pause"
            self.main_btn.icon = ft.Icons.PLAY_ARROW_ROUNDED if paused else ft.Icons.PAUSE_ROUNDED
            self.side_btn.content, self.side_btn.visible = "Skip break", True
        self.label.read_only = self.phase == "focus"
        done_in_set = (self.session - 1) + (1 if self.phase == "break" else 0)
        self.dots.controls = [
            ft.Container(
                width=12,
                height=12,
                border_radius=12,
                bgcolor=INK if i < done_in_set else None,
                border=ft.Border.all(2, INK),
            )
            for i in range(SET_SIZE)
        ]
        if self.done_today:
            self.reward.value = (
                f"{self.done_today} session{'s' if self.done_today > 1 else ''} done this sitting"
            )

    # ---------- open / close ----------

    def _set_tabs(self, visible: bool) -> None:
        """The phone tab bar sits above overlays, so hide it while the timer is open."""
        if self.page.navigation_bar:
            self.page.navigation_bar.visible = visible

    async def show(self) -> None:
        self.open = True
        self._set_tabs(False)  # take over the whole screen
        self.page.overlay.append(self.layer)
        self.page.update()
        await asyncio.sleep(0.03)
        self.layer.opacity = 1.0
        self.page.update()
        self.page.run_task(self._drift)
        await self._tick()

    def _close(self, _e=None) -> None:
        if self.phase == "focus":
            self._give_up()
        self.open = False
        self.layer.opacity = 0.0
        self.page.update()
        self.page.run_task(self._remove)

    async def _remove(self) -> None:
        await asyncio.sleep(0.45)
        if self.layer in self.page.overlay:
            self.page.overlay.remove(self.layer)
        self._set_tabs(True)
        self.app.focus = None
        self.page.update()


def open_focus(app) -> None:
    if getattr(app, "focus", None):
        return
    app.focus = FocusScreen(app)
    app.page.run_task(app.focus.show)
