"""Focus timer (v1.3, v1.9): a full-screen Pomodoro session under a warm "sun lamp".

25 min focus, 5 min break, 15 min break after every 4th session. A finished
focus session gives +10 XP and +INT (see `Game.complete_focus`). Time is
worked out from the start clock, so leaving the app doesn't break it.

v2.0: a scroll wheel picks the skill you're learning; the finished minutes go to
that skill (rules in core/skills.py). It locks to your pick while the timer runs.

v1.9 adds:
  - a glowing sun that slowly wanders around the screen (the "sun lamp"),
  - a sunflower in a pot that grows one stage per finished session and blooms
    every 4th (rules in core/garden.py, art drawn by tools/sunflower_art.py),
  - soft, original background music while you focus (tools/make_focus_music.py)
    and a chime when a session ends. The note button at the top mutes the music only.

v2.5 adds iPhone notifications (FocusAlerts): a lock-screen banner while a
session or break runs, and an alert with sound when it ends, even with the
screen off. Words in core/focus_alerts.py, bridge in extensions/flet-notify.

How it's built: the whole screen is one layer in `page.overlay`, on top of
the tabs. Two small loops run while it's open: `_tick` (every second, updates
the ring) and `_drift` (every few seconds, moves the sun and light blobs and
sways the plant).
"""

import asyncio
import math
import random
from datetime import datetime, timedelta

import flet as ft

from life_up.core import focus_alerts as words
from life_up.core.garden import SET_SIZE, garden
from life_up.ui import theme as t
from life_up.ui.skill_tree import goal_role
from life_up.ui.skills import hours_text

try:  # music needs the flet-audio extension; the timer still works without it
    import flet_audio as fa
except ImportError:  # pragma: no cover
    fa = None

FOCUS_MIN, SHORT_BREAK_MIN, LONG_BREAK_MIN = 25, 5, 15
MUSIC_VOLUME = 0.35  # soft: background, not a concert

# Sun-lamp palette: warm, never one flat colour.
LAMP_BASE = ["#F59E0B", "#F97316", "#EA580C"]
LAMP_BLOBS = ["#FDE68A", "#FFB347", "#FB923C", "#FEF3C7", "#F97316"]
INK = "#3B1706"  # dark warm brown for text on the bright lamp
INK_SOFT = ft.Colors.with_opacity(0.65, INK)
SUN_SIZE = 380
WHEEL_ROW = 34  # height of one skill on the wheel
WHEEL_H = 124


class FocusSound:
    """Background music + end chime. Every call is safe even if audio can't play."""

    def __init__(self, page: ft.Page, on: bool):
        self.page, self.on = page, on
        self.music = self.chime = None
        self.playing = False
        self._started = False  # first start plays from the top, later ones resume
        if fa is None:
            return
        self.music = fa.Audio(src="audio/focus_ambient.m4a", volume=0.0, release_mode=fa.ReleaseMode.LOOP)
        self.chime = fa.Audio(src="audio/focus_chime.m4a", volume=0.6, release_mode=fa.ReleaseMode.STOP)
        page.services.extend([self.music, self.chime])

    async def _safe(self, coro) -> None:
        try:
            await coro
        except Exception as err:  # noqa: BLE001  no audio device, missing extension...: stay quiet
            print(f"Focus sound skipped: {err}")

    async def start(self) -> None:
        """Start (or continue) the music with a slow fade-in."""
        if not (self.on and self.music) or self.playing:
            return
        self.playing = True
        self.music.volume = 0.0
        await self._safe(self.music.resume() if self._started else self.music.play())
        self._started = True
        for step in range(1, 11):  # ~3 s fade-in
            if not self.playing:
                return
            self.music.volume = MUSIC_VOLUME * step / 10
            self.music.update()
            await asyncio.sleep(0.3)

    async def stop(self) -> None:
        if not (self.music and self.playing):
            return
        self.playing = False
        for step in range(9, -1, -1):  # ~1 s fade-out
            self.music.volume = MUSIC_VOLUME * step / 10
            self.music.update()
            await asyncio.sleep(0.1)
        await self._safe(self.music.pause())

    async def ding(self) -> None:
        """The "timer went off" sound. Plays even with music muted (Ayush asked for it)."""
        if self.chime:
            await self._safe(self.chime.play())

    async def silence(self) -> None:
        """Screen closed: stop at once and let go of the players."""
        self.playing = False
        if self.music:
            await self._safe(self.music.pause())
        for a in (self.music, self.chime):
            if a and a in self.page.services:
                self.page.services.remove(a)


class FocusAlerts:
    """iPhone notifications for the timer (v2.5), through the flet-notify extension.

    When a phase starts we post a quiet "running" banner and schedule a "done"
    one (with sound) for the end time. iOS delivers the scheduled one by itself,
    so it works with the screen off or the app closed. Pausing, giving up or
    closing the timer cancels them. On the Mac (no notifier) every call does nothing.
    """

    RUNNING, DONE = 101, 102  # fixed ids, so a new banner replaces the old one

    def __init__(self, app):
        self.n = getattr(app, "notifier", None)
        self.asked = False

    async def _safe(self, coro) -> None:
        try:
            await coro
        except Exception as err:  # noqa: BLE001  never let a banner break the timer
            print(f"Focus notification skipped: {err}")

    async def phase(self, running: tuple[str, str], done: tuple[str, str], ends: datetime) -> None:
        if not self.n:
            return
        if not self.asked:  # Apple's "Allow notifications?" sheet, first time only
            self.asked = True
            await self._safe(self.n.request_permission())
        await self.clear()
        await self._safe(self.n.show(self.RUNNING, *running))
        await self._safe(self.n.schedule(self.DONE, *done, at=ends))

    async def clear(self) -> None:
        if self.n:
            await self._safe(self.n.cancel(self.DONE))
            await self._safe(self.n.cancel(self.RUNNING))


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
        self.finished = app.game.stats.focus_count()  # all-time finished sessions
        self.session = garden(self.finished).session  # the set of 4 carries over between days
        self.alerts = FocusAlerts(app)
        self.sound = FocusSound(self.page, app.game.setting("focus_sound", "on") == "on")
        height = self.page.height or 900  # smaller screens get a smaller ring and plant
        ring, self.plant_h = (180, 120) if height < 780 else (210, 150) if height < 900 else (260, 200)

        self.blobs = [self._blob(c) for c in LAMP_BLOBS]
        self.sun = ft.Container(
            width=SUN_SIZE,
            height=SUN_SIZE,
            left=(self.page.width or 400) * 0.55,
            top=40,
            border_radius=SUN_SIZE,
            gradient=ft.RadialGradient(
                colors=[
                    "#FFFFFF",
                    "#FFFBEB",
                    "#FEF08A",
                    ft.Colors.with_opacity(0.55, "#FDE047"),
                    ft.Colors.with_opacity(0, "#FBBF24"),
                ],
                stops=[0.0, 0.1, 0.2, 0.45, 1.0],
            ),
            scale=1.0,
            animate_position=ft.Animation(11000, ft.AnimationCurve.EASE_IN_OUT),
            animate_scale=ft.Animation(2500, ft.AnimationCurve.EASE_IN_OUT),
        )
        self.plant_img = ft.Image(src=self._plant_src(), height=self.plant_h, fit=ft.BoxFit.CONTAIN)
        self.plant = ft.Container(
            ft.AnimatedSwitcher(
                self.plant_img,
                transition=ft.AnimatedSwitcherTransition.SCALE,
                duration=700,
                switch_in_curve=ft.AnimationCurve.EASE_OUT_BACK,
            ),
            height=self.plant_h,
            rotate=ft.Rotate(0, alignment=ft.Alignment.BOTTOM_CENTER),
            scale=1.0,
            animate_rotation=ft.Animation(3000, ft.AnimationCurve.EASE_IN_OUT),
            animate_scale=ft.Animation(1500, ft.AnimationCurve.EASE_IN_OUT),
        )
        self.plant_name = ft.Text("", size=15, font_family="BodyBold", color=INK)
        self.plant_hint = ft.Text("", size=12, color=INK_SOFT)
        self.grown_text = ft.Text("", size=12, color=INK_SOFT)
        self.sound_btn = ft.IconButton(icon_color=INK, on_click=self._toggle_sound)
        self.ring = ft.ProgressRing(
            value=1.0,
            width=ring,
            height=ring,
            stroke_width=10,
            color=INK,
            bgcolor=ft.Colors.with_opacity(0.18, "#FFFFFF"),
            stroke_cap=ft.StrokeCap.ROUND,
        )
        self.time_text = ft.Text(f"{FOCUS_MIN:02d}:00", size=64, font_family="Display", color=INK)
        self.phase_text = ft.Text("READY", size=13, font_family="BodyBold", color=INK_SOFT)
        self.picked = app.game.skills.last_used()  # skill id, or None for "Just focus"
        self.picker_box = ft.Container(width=320)  # the wheel, or the locked pick while running
        self._load_skills(first_time=True)
        self._show_wheel()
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
        self.reward = ft.Text("", size=13, color=INK_SOFT)

        garden_row = ft.Row(
            [
                self.plant,
                ft.Column(
                    [self.plant_name, self.plant_hint, self.dots_row(), self.grown_text],
                    spacing=4,
                    tight=True,
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.END,
            spacing=14,
        )
        center = ft.Column(
            [
                ft.Row(
                    [
                        ft.Text("FOCUS · INT", size=13, font_family="BodyBold", color=INK_SOFT),
                        ft.Row(
                            [
                                self.sound_btn,
                                ft.IconButton(ft.Icons.CLOSE_ROUNDED, icon_color=INK, on_click=self._close),
                            ],
                            spacing=0,
                            tight=True,
                        ),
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
                            width=ring,
                            height=ring,
                            alignment=ft.Alignment.CENTER,
                        ),
                    ],
                    width=ring,
                    height=ring,
                ),
                ft.Container(height=4),
                self.picker_box,
                garden_row,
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
                    self.sun,
                    ft.SafeArea(ft.Container(center, padding=20, expand=True), expand=True),
                ],
                expand=True,
            ),
            opacity=0.0,
            animate_opacity=ft.Animation(400),
        )
        self._render()

    # ---------- the skill wheel (v2.0) ----------

    def _load_skills(self, first_time: bool = False) -> None:
        """Wheel order: skills you've started, then your goal role's, then the rest."""
        needs = goal_role(self.app).needs
        self.skills = sorted(
            self.app.game.skills.all(), key=lambda k: 0 if k.minutes else 1 if k.name in needs else 2
        )
        ids = [k.id for k in self.skills]
        if self.picked not in ids and (first_time or self.picked is not None):
            self.picked = ids[0] if ids else None  # never studied, or that skill was hidden

    def _skill(self):
        return next((k for k in self.skills if k.id == self.picked), None)

    def _show_wheel(self) -> None:
        """An iPhone-style wheel: your skills, then "Just focus"."""
        choices = [(k.id, k.name) for k in self.skills] + [(None, "Just focus")]
        index = next(i for i, (skill_id, _) in enumerate(choices) if skill_id == self.picked)
        self.skill_info = ft.Text("", size=13, font_family="BodyMedium", color=INK_SOFT)

        def on_change(e):
            self.picked = choices[int(e.data)][0]
            self._render()
            self.page.update()

        self.wheel = ft.CupertinoPicker(
            [
                ft.Container(
                    ft.Text(name, size=20, font_family="BodyBold", color=INK), alignment=ft.Alignment.CENTER
                )
                for _, name in choices
            ],
            selected_index=index,
            item_extent=WHEEL_ROW,
            height=WHEEL_H,
            width=300,
            squeeze=1.2,
            selection_overlay=ft.Container(
                border_radius=12,
                bgcolor=ft.Colors.with_opacity(0.14, "#FFFFFF"),
                border=ft.Border.all(1, ft.Colors.with_opacity(0.2, INK)),
            ),
            on_change=on_change,
        )
        self.picker_box.content = ft.Column(
            [
                ft.Row(
                    [
                        ft.Text("What are you learning?", size=15, font_family="BodyBold", color=INK),
                        ft.IconButton(
                            ft.Icons.ADD_ROUNDED,
                            icon_color=INK,
                            icon_size=18,
                            width=30,
                            height=30,
                            padding=0,
                            tooltip="Add a skill",
                            on_click=self._show_add,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=2,
                ),
                self.wheel,
                self.skill_info,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=2,
            tight=True,
        )

    def _show_add(self, _e=None) -> None:
        """Swap the wheel for a text box to name a new skill."""

        def back(_e=None):
            self._load_skills()
            self._show_wheel()
            self._render()
            self.page.update()

        def save(_e=None):
            if field.value and field.value.strip():
                self.picked = self.app.game.skills.add(field.value)
            back()

        field = ft.TextField(
            hint_text="New skill, e.g. Power BI",
            autofocus=True,
            max_length=60,
            counter="",
            text_align=ft.TextAlign.CENTER,
            border_color=ft.Colors.with_opacity(0.35, INK),
            focused_border_color=INK,
            color=INK,
            hint_style=ft.TextStyle(color=INK_SOFT),
            cursor_color=INK,
            border_radius=16,
            on_submit=save,
        )
        style = ft.ButtonStyle(color=INK)
        self.picker_box.content = ft.Column(
            [
                field,
                ft.Row(
                    [
                        ft.TextButton("Cancel", on_click=back, style=style),
                        ft.TextButton("Add skill", on_click=save, style=style),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
            ],
            tight=True,
        )
        self.page.update()

    def _show_locked(self) -> None:
        """While the timer runs, the wheel becomes one quiet line."""
        k = self._skill()
        words = [ft.Text(k.name if k else "Just focus", size=18, font_family="BodyBold", color=INK)]
        if k:
            words.append(ft.Text(k.level.name, size=13, font_family="BodyMedium", color=INK_SOFT))
        self.picker_box.content = ft.Container(
            ft.Row(words, alignment=ft.MainAxisAlignment.CENTER, spacing=10),
            border=ft.Border.all(1.5, ft.Colors.with_opacity(0.5, INK)),
            border_radius=16,
            bgcolor=ft.Colors.with_opacity(0.18, "#FFFFFF"),
            padding=12,
        )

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
        """Move the sun lamp and light blobs, breathe the glow and sway the plant.

        The sun travels a slow loop around the screen (a wobbly ellipse), so it
        feels like light moving across a room rather than random jumps.
        """
        beat = 0
        while self.open:
            w = self.page.width or 400
            h = self.page.height or 800
            if beat % 2 == 0:
                for b in self.blobs:
                    b.left = random.uniform(-b.width / 2, w - b.width / 2)
                    b.top = random.uniform(-b.height / 2, h - b.height / 2)
                    b.scale = random.uniform(0.8, 1.25)
            if beat % 3 == 0:  # next point on the sun's loop every ~9 s
                angle = beat / 3 * (math.pi / 3) + random.uniform(-0.3, 0.3)
                cx = w / 2 + math.cos(angle) * w * 0.42
                cy = h / 2 + math.sin(angle) * h * 0.40
                self.sun.left = cx - SUN_SIZE / 2
                self.sun.top = cy - SUN_SIZE / 2
            self.sun.scale = 1.12 if beat % 2 else 0.95  # slow "breathing" glow
            running = self.phase == "focus" and self.paused_at is None
            sway = 0.035 if running else 0.015
            self.plant.rotate.angle = sway if beat % 2 else -sway
            if self._garden().stage == SET_SIZE:  # a bloom glows and pulses
                self.plant.scale = 1.06 if beat % 2 else 1.0
            else:
                self.plant.scale = 1.0
            self.page.update()
            beat += 1
            await asyncio.sleep(3)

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

    def _start_phase(self, phase: str, minutes: int, start: datetime | None = None) -> None:
        """Start a focus session or break. `start` is when it really began (default: now)."""
        self.phase, self.phase_minutes = phase, minutes
        self.phase_start, self.paused_at, self.paused_seconds = start or datetime.now(), None, 0.0
        self._show_locked()
        if phase == "focus":
            self.focus_started = self.phase_start
            self.page.run_task(self.sound.start)
        self._notify()
        self._update_plant()

    def _ends_at(self) -> datetime:
        return datetime.now() + timedelta(seconds=self._remaining())

    def _notify(self) -> None:
        """(Re)post the lock-screen banner and schedule the end alert for this phase."""
        ends = self._ends_at()
        if ends <= datetime.now():
            return
        if self.phase == "focus":
            long_break = self.session % SET_SIZE == 0
            skill = self._skill()
            running = words.focus_running(ends, self.session, skill.name if skill else None)
            done = words.focus_done(self.finished + 1, LONG_BREAK_MIN if long_break else SHORT_BREAK_MIN)
        else:
            running = words.break_running(ends, self.phase_minutes)
            done = words.break_done(garden(self.finished).session)
        self.page.run_task(self.alerts.phase, running, done, ends)

    # ---------- the sunflower ----------

    def _garden(self):
        return garden(self.finished, focusing=self.phase == "focus")

    def _plant_src(self) -> str:
        return f"sunflower/stage_{self._garden().stage}.png"

    def _update_plant(self) -> None:
        src = self._plant_src()
        if self.plant_img.src != src:  # a new Image makes AnimatedSwitcher play the grow animation
            self.plant_img = ft.Image(src=src, height=self.plant_h, fit=ft.BoxFit.CONTAIN)
            self.plant.content.content = self.plant_img

    def dots_row(self) -> ft.Row:
        self.dots = ft.Row(spacing=6, tight=True)
        return self.dots

    def _phase_over(self) -> None:
        ended = self.phase_start + timedelta(seconds=self.phase_minutes * 60 + self.paused_seconds)
        if self.phase == "focus":
            before = self.app.game.status()
            skill = self._skill()
            xp = self.app.game.complete_focus(self.focus_started, FOCUS_MIN, skill_id=self.picked)
            gains = f"+{xp} XP, +INT" + (f", +{FOCUS_MIN} min {skill.name}" if skill else "")
            self._load_skills()
            self.done_today += 1
            self.finished += 1
            self.page.run_task(self.sound.stop)
            self.page.run_task(self.sound.ding)
            long_break = self.session % SET_SIZE == 0
            if long_break:
                self.app.toast(f"Bloomed! {gains}", t.GOLD, ft.Icons.LOCAL_FLORIST_ROUNDED)
            else:
                self.app.toast(f"Focus done! {gains}", t.GOLD, ft.Icons.PSYCHOLOGY_ROUNDED)
            self.app.after_xp_change(before)
            if skill:
                self.app.check_skill_up(skill, before)
            # The break starts when the timer ran out, even if the phone was locked then.
            self._start_phase("break", LONG_BREAK_MIN if long_break else SHORT_BREAK_MIN, start=ended)
        else:  # break over: wait for the next session
            self.page.run_task(self.sound.ding)
            self._skip_break()

    # ---------- buttons ----------

    def _main_click(self, _e=None) -> None:
        if self.phase == "ready":
            self._start_phase("focus", FOCUS_MIN)
        elif self.paused_at is None:  # pause
            self.paused_at = datetime.now()
            self.page.run_task(self.sound.stop)
            self.page.run_task(self.alerts.clear)
        else:  # resume
            self.paused_seconds += (datetime.now() - self.paused_at).total_seconds()
            self.paused_at = None
            if self.phase == "focus":
                self.page.run_task(self.sound.start)
            self._notify()  # new end time
        self._render()
        self.page.update()

    def _give_up(self, _e=None) -> None:
        if self.phase == "focus":
            minutes = self._elapsed() / 60
            if minutes >= 1:
                self.app.game.abandon_focus(
                    self.focus_started, round(minutes, 1), self._skill().name if self._skill() else ""
                )
            self.phase, self.phase_start = "ready", None
            self._show_wheel()
            self.page.run_task(self.sound.stop)
            self.page.run_task(self.alerts.clear)
            self._update_plant()
        elif self.phase == "break":  # "Skip break"
            self._skip_break()
        self._render()
        self.page.update()

    def _toggle_sound(self, _e=None) -> None:
        self.sound.on = not self.sound.on
        self.app.game.set_setting("focus_sound", "on" if self.sound.on else "off")
        running = self.phase == "focus" and self.paused_at is None
        if not self.sound.on:
            self.page.run_task(self.sound.stop)
        elif running:
            self.page.run_task(self.sound.start)
        self.app.toast(
            "Focus music on" if self.sound.on else "Focus music off",
            t.TEXT,
            ft.Icons.MUSIC_NOTE_ROUNDED if self.sound.on else ft.Icons.MUSIC_OFF_ROUNDED,
        )
        self._render()
        self.page.update()

    def _skip_break(self) -> None:
        self.page.run_task(self.alerts.clear)
        self.session = garden(self.finished).session
        self.phase, self.phase_start, self.phase_minutes = "ready", None, FOCUS_MIN
        self._show_wheel()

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
        k = self._skill()
        self.skill_info.value = (
            f"{k.level.name} · {hours_text(k.minutes)}" if k else "No skill, still +XP and +INT"
        )
        self.reward.value = f"Finish: +10 XP, +INT{f', +{FOCUS_MIN} min {k.name}' if k else ''}"
        g = self._garden()
        done_in_set = SET_SIZE if g.stage == SET_SIZE else g.stage
        self.dots.controls = [
            ft.Container(
                width=10,
                height=10,
                border_radius=10,
                bgcolor=INK if i < done_in_set else None,
                border=ft.Border.all(2, INK),
            )
            for i in range(SET_SIZE)
        ]
        self.plant_name.value = g.name
        left_to_bloom = SET_SIZE - done_in_set
        if g.stage == SET_SIZE:
            self.plant_hint.value = "Grown! Next session plants a seed"
        elif self.phase == "focus":
            self.plant_hint.value = "Growing while you focus..."
        else:
            self.plant_hint.value = f"{left_to_bloom} more session{'s' if left_to_bloom > 1 else ''} to bloom"
        self.grown_text.value = f"Sunflowers grown: {g.grown}"
        self.sound_btn.icon = ft.Icons.MUSIC_NOTE_ROUNDED if self.sound.on else ft.Icons.MUSIC_OFF_ROUNDED
        self.sound_btn.tooltip = "Music on (tap to mute)" if self.sound.on else "Music off (tap to play)"
        self._update_plant()
        if self.done_today and self.phase != "ready":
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
        self.sound.playing = False
        self.open = False
        self.layer.opacity = 0.0
        self.page.update()
        self.page.run_task(self._remove)

    async def _remove(self) -> None:
        await asyncio.sleep(0.45)
        await self.sound.silence()
        await self.alerts.clear()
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
